# 第10章 日志、上下文与资源生命周期

> **本章关联正式规则**：
> - [PY-LOG-001 日志应带结构化上下文与关联 ID，消息模板与参数分离](../rules/PY-LOG-001.md)（【推荐】）
> - [PY-LOG-002 异常日志应保留堆栈且脱敏，禁止把秘密与个人数据写进日志](../rules/PY-LOG-002.md)（【强制】）
> - [PY-LOG-003 按可行动性选择日志级别：ERROR 须有人处理，DEBUG 默认关闭](../rules/PY-LOG-003.md)（【参考】）
> - [PY-RES-001 明确资源所有权并在正常与异常路径下确定释放自有资源，不得误关调用方借入资源](../rules/PY-RES-001.md)（【强制】）

## 1. 本章解决什么工程问题

线上系统出问题时，真正拖慢恢复速度的往往不是没有日志，而是**日志杂乱、泄露凭据、缺少请求上下文，以及异常路径下资源泄漏导致连接池枯竭或文件句柄打满**：

1. **库模块私自配置全局日志**：第三方或内部公共库调用 `logging.basicConfig()`，劫持整个宿主应用的日志格式与输出目标。
2. **同一异常被层层重复打印堆栈**：底层 `logger.exception()` 记一次，中层捕获再记一次，顶层中间件再记一次，一条故障刷出三倍告警噪音。
3. **日志泄露凭据或引发编码崩溃**：直接把整份 HTTP 请求头、环境变量字典或带不可编码字符的路径打印进日志，既带来安全隐患，也可能在 Windows 非 UTF-8 管道中触发 `UnicodeEncodeError`。
4. **资源所有权不清**：函数在失败路径忘记释放自己打开的资源，或反过来擅自关闭了调用方借入的共享连接/文件句柄。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 服务端、后台任务、数据处理与 CLI 工程。
- **标准库核心原语**：`logging`、`contextvars.ContextVar`、`contextlib`（`ExitStack`、`AsyncExitStack`、`closing`、`contextmanager`、`asynccontextmanager`）在 Python `3.11–3.15` 全线可用。

---

## 3. 核心工程决策

### 3.1 标准库 `logging` 的正确组织方式

1. **按模块层次获取日志器**：每个模块顶层统一写 `logger = logging.getLogger(__name__)`。不要直接调用根日志函数 `logging.info(...)`（它会隐式初始化根处理器并抹掉模块来源层次）。
2. **严格区分“应用入口”与“库模块”的配置职责**：
   - 仅由**最终应用入口**（如 Web 服务启动脚本、CLI `main()`）通过 `logging.config.dictConfig(...)` 统一配置 handler、formatter、级别与输出流；
   - **公共库与业务模块不要调用 `logging.basicConfig()` 或私自挂载 `StreamHandler`**（若有必要防止旧调用方无配置时发出 `No handlers` 告警，仅可挂载 `logging.NullHandler()`）。
3. **延迟格式化参数而非无条件 f-string**：调用 `logger.debug("parsed line=%d sku=%s", line_no, sku)`，在级别未开启时跳过字符串拼接开销，且便于结构化日志过滤器或 Sentry 等平台按模板聚合同类日志。

### 3.2 日志级别与结构化信息

| 级别 | 准确工程语义 | 反例 |
| --- | --- | --- |
| `DEBUG` | 排障级内部状态与细粒度追踪，生产默认关闭 | 把高频逐行解析细节打成 `INFO` 撑爆磁盘 |
| `INFO` | 关键业务里程碑、启动/关闭与批处理汇总（如导入完成条数） | 正常校验失败打成 `ERROR` 制造告警风暴 |
| `WARNING` | 可自恢复的异常态势、降级路径、接近阈值或废弃接口调用 | 遇到不可恢复的持久写失败只打 `WARNING` |
| `ERROR` | 单次请求或任务明确失败，需要人工关注或告警介入 | 捕获异常记了 `ERROR` 后继续向上抛给上层再记一次 |
| `CRITICAL` | 进程级不可继续运行的严重故障 | 把普通用户输入错误记成 `CRITICAL` |

**结构化字段习惯**：在关键业务事件中统一记录可检索的键值对（如 `batch_id`、`request_id`、`line_number`、`error_code`、`duration_ms`），生产服务可通过 `extra={...}` 或 JSON Formatter 输出结构化日志供检索聚合。

### 3.3 异常日志：单一责任点原则

- 在最终处理异常的边界记录一次。只有异常信息、参数与原因链均可安全展示时才记录堆栈。否则记录稳定错误码和脱敏关联标识，避免把外部原文传给日志。
- 中间层如果只是补充领域上下文并 `raise DomainError(...) from exc`（见 [PY-EXC-001](../rules/PY-EXC-001.md)），**不要**重复打印同一异常的完整堆栈；如需在中间层附加上下文，优先用 `exc.add_note(...)`（Python 3.11+）或领域异常属性带给边界层统一记录。

### 3.4 敏感字段保护与日志脱敏

- **不要记录原始秘密**：密码、API Key、Bearer Token、Cookie、Session ID、私钥、带口令的数据库连接串、身份证号/银行卡号等均不得以明文写入日志、异常消息或测试报告。
- **不要原样回显不可信外部环境变量或完整宿主机路径**：如本仓库 `tools/_common.py` 的脱敏策略所示，日志仅保留变量名、可信选项名称与拒绝原因，将敏感或不可信值替换为 `<redacted>`，并在输出流编码受限时采用安全转义（而非 `errors="ignore"`）防止控制台崩溃。

### 3.5 上下文传播与 `contextvars`

在多线程和 `asyncio` 并发服务中，**不要用 `threading.local()` 存放 `request_id`、`tenant_id` 或 `trace_id`**——在异步事件循环里，同一线程会交替调度成百上千个协程，`threading.local()` 会导致不同请求的上下文互相串台！

- 统一使用标准库 `contextvars.ContextVar`：
  - `asyncio.Task` 默认复制创建时的上下文。上下文里绑定的可变对象仍可能共享，建议绑定不可变的请求标识。
  - 修改上下文时保留 `token = request_id_var.set(rid)`，并在 `try...finally: request_id_var.reset(token)` 中恢复原上下文，避免池化线程或复用 Worker 残留上一次请求的上下文。

### 3.6 资源所有权：`with`、`contextlib` 与 `ExitStack`

清晰界定**谁创建，谁负责释放（Ownership）**：

1. **固定资源用 `with` / `async with`**：打开文件、锁、临时目录、HTTP 会话时使用上下文管理器，确保正常与异常路径确定释放，不依赖 CPython 引用计数回收（PyPy、循环引用或异常回溯帧都会延迟 `__del__` 触发！）。
2. **动态数量或条件性资源使用 `contextlib.ExitStack` / `AsyncExitStack`**：当一个函数需要根据入参数量打开多个文件、或在满足某条件时才额外申请锁/临时资源时，`ExitStack` 按后进先出（LIFO）顺序可靠清理所有已成功进入的资源，哪怕第 3 个资源初始化失败，前 2 个也保证完整关闭。
3. **区分“自己创建的资源”与“调用方借入的资源”**：
   - 如果函数支持既接收文件路径（函数自己 `open`）又接收已打开的文件流（调用方借出），**不能在结束时无条件关闭调用方传入的流**；
   - 借助 `ExitStack` 只把自己 `open()` 的句柄登记到 `stack.enter_context(...)`，借入的流直接借用而不入栈，从而在正常与异常路径下严格遵守所有权边界。
4. **特别注意 `sqlite3.Connection` 的 `with` 语义**：`with sqlite3.connect(...) as conn:` 只管理事务提交/回滚，**不会关闭连接**！必须配合 `contextlib.closing(conn)` 或外层 `try...finally: conn.close()` 确保句柄及时释放（详见 [第16章](./16-databases-transactions-and-cache.md) 与 [PY-DBT-001](../rules/PY-DBT-001.md)）。

---

## 4. 实战案例：批量导入中途失败时精确区分自有与借入资源（关联 `PY-RES-001`）

正式示例用 `ExitStack` 关闭自有文件，保留调用方借出的流。下面的代码是教学片段，完整实现和断言见下列链接。

> **实测依据** [PY-RES-001](../rules/PY-RES-001.md) · [`count_non_empty_lines_owned`](../../examples/patterns/resources_and_io.py) · [`count_lines_closes_borrowed_stream`](../../fixtures/counterexamples/stage3_patterns.py) · [`test_py_res_001_exit_stack_preserves_borrowed_stream_and_closes_owned_file`](../../tests/test_stage3_resources_time_money.py)

```python
# 教学正例：用 ExitStack 管理条件性自有资源，不误关调用方借出的流对象

from contextlib import ExitStack
from pathlib import Path
from typing import TextIO


def count_non_empty_lines(source: Path | TextIO) -> int:
    """支持传入路径（自有打开并关闭）或已打开文本流（借用但不关闭）。"""
    with ExitStack() as stack:
        if isinstance(source, Path):
            stream: TextIO = stack.enter_context(source.open("r", encoding="utf-8"))
        else:
            stream = source

        count = 0
        for line in stream:
            if line.strip() == "CORRUPT_TRIGGER":
                raise ValueError("corrupt sentinel encountered")
            if line.strip():
                count += 1
        return count
```

**可观察对比**：
- 传入 `Path` 且中途抛出 `ValueError` 时：`ExitStack` 立刻关闭内部打开的文件句柄，Windows 下不会残留文件锁导致无法删除临时文件；
- 传入调用方打开的 `io.StringIO` 或共享日志流且中途抛错时：`stream.closed` 保持 `False`，调用方仍可决定读取剩余位置、回滚或由自己统一关闭。

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| 明显未通过 `with` 打开文件、日志格式化风格 | Ruff 可选规则集（如 `SIM115`、`G004`，当前仓库未强制启用）提供有限线索 | 跨函数传递的资源所有权、`sqlite3.Connection` 误以为 `with` 会关闭、异步上下文 `ContextVar.reset` 遗漏 |
| 日志脱敏、禁止重复打堆栈、禁止 `threading.local` 用于异步 | 静态工具无法通用判定 | 必须结合脱敏负向回归测试（含虚构秘密标记验证日志中不出现）与人工评审 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-LOG-001](../rules/PY-LOG-001.md) · [PY-LOG-002](../rules/PY-LOG-002.md) · [PY-LOG-003](../rules/PY-LOG-003.md) · [PY-RES-001](../rules/PY-RES-001.md)
- [第9章 异常处理与错误模型](./09-exceptions-and-error-models.md)：异常链传递与单一日志记录边界。
- [第14章 异步编程与结构化并发](./14-async-and-structured-concurrency.md)：`AsyncExitStack` 与取消清理（[PY-ASY-001](../rules/PY-ASY-001.md)）。
- [第16章 数据库、事务与缓存一致性](./16-databases-transactions-and-cache.md)：数据库连接关闭与事务边界（[PY-DBT-001](../rules/PY-DBT-001.md)）。
- [第20章 安全编码及配置管理](./20-security-and-configuration.md)：凭据脱敏与安全日志基线。

---

## 7. 权威来源

- [asyncio.Task](https://docs.python.org/3.11/library/asyncio-task.html#asyncio.Task)（官方文档，2026-12-18 核验）

- [Python 3.15 Standard Library — logging & Logging HOWTO](https://docs.python.org/3.15/howto/logging.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — contextlib (`ExitStack`, `AsyncExitStack`, `closing`)](https://docs.python.org/3.15/library/contextlib.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — contextvars](https://docs.python.org/3.15/library/contextvars.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 业务或库模块是否误调了 `logging.basicConfig()` 或在导入期向根日志器添加了 handler？
2. 异常是否在捕获并重新抛出的每一层都被重复 `logger.exception()` 打印？
3. 日志与错误消息中是否可能输出原始凭据、Token、完整请求体或未脱敏的环境变量值？
4. 异步或并发请求上下文是否使用了 `ContextVar` 并在 `finally` 中 `reset(token)`？
5. 所有文件、连接、临时目录与客户端会话是否都在明确的 `with`/`ExitStack` 中释放，且没有误关闭调用方借入的资源？

---

## 补充：常用写法与取舍

级别乱用是最常见的毛病：什么都 ERROR，每分钟刷两百条，值班的人早把告警静音了，真出事时没人爬起来。§3.2 的级别表之外，判断标准就一条——这条日志响起来，要不要有人爬起来处理？不要的就别打 ERROR。异常同理，在处理边界记一次并带堆栈，每层都记一遍，同一故障在日志里出现五次，统计和告警全被放大。

结构化字段也有成本：字段名一旦进了检索系统，改名就意味着历史查询失效，得当接口来管；高基数字段（比如把用户 ID 当指标标签）会把监控系统撑爆，放日志里可以、放指标里不行。本地开发时结构化日志读着确实费劲，可以靠格式器在终端渲染成人话，而不是退回拼字符串。

相关正式规则：[PY-LOG-001](../rules/PY-LOG-001.md)、[PY-LOG-002](../rules/PY-LOG-002.md)、[PY-LOG-003](../rules/PY-LOG-003.md)。
