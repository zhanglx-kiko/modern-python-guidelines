# 第9章 异常处理与错误模型

> **本章关联正式规则**：
> - [PY-EXC-001 在异常边界转换为领域异常时必须显式保留或裁决原始原因链](../rules/PY-EXC-001.md)（【强制】，Ruff `B904` 已启用并核对诊断位置）
> - [PY-EXC-002 禁止裸 `except:` 与静默吞掉业务异常或系统控制信号](../rules/PY-EXC-002.md)（【强制】，Ruff `E722` 局部覆盖）
> - [PY-EXC-003 领域异常应成层次：基类统一捕获，子类区分可重试与不可重试](../rules/PY-EXC-003.md)（【推荐】）

## 1. 本章解决什么工程问题

Python 以异常作为核心错误传播机制，但缺乏清晰的错误分层与异常链管理时，线上故障排查会瞬间失明：

1. **裸 `except:` 或无再抛出的 `BaseException` 捕获吞掉控制信号**：意外拦截 `KeyboardInterrupt`、`SystemExit` 和 `asyncio.CancelledError`，导致中断停机失效、超时语义失真或任务状态错乱。
2. **转换异常时未显式裁决原因链**：在 `except` 块里直接 `raise DomainError("parse failed")` 却不写 `from exc` 或 `from None`，仅留隐式 `__context__` 而保持 `__cause__ is None`，让调用方与排障日志难以区分“有意转译的直接根因”与“处理过程中意外次生异常”。
3. **静默吞错或把所有错塞进 `except Exception: return None`**：掩盖真实代码 Bug（如 `KeyError`、`AttributeError`、`TypeError`），使数据静默丢失。
4. **混淆“库内部异常”“批量记录级错误”和“进程/HTTP 协议错误”**：把底层 SQLite 或 JSON 异常直接暴露给外部调用方，或在逐行导入时因为一行坏数据炸掉整批任务。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 通用库、CLI 工具、批处理任务与服务端应用。
- **关键语言特性**：
  - `raise NewError(...) from exc` 指明原因。`from None` 的语法来自 PEP 409，Python 3.3 采用 PEP 415 的实现，抑制默认展示会保留 `__context__`。状态与替代关系见 [PY-EXC-001](../rules/PY-EXC-001.md)。
  - `ExceptionGroup`、`BaseExceptionGroup` 与 `except*` 语法自 **Python 3.11** 正式引入（[PEP 654](https://peps.python.org/pep-0654/)，Final，3.11），与 `asyncio.TaskGroup` 紧密配合；
  - `BaseException.add_note(note)` 同样自 **Python 3.11** 引入（[PEP 678](https://peps.python.org/pep-0678/)，Final，3.11），适合在不更换异常类型的前提下附加行号、SKU 或批次上下文。

---

## 3. 核心工程决策

### 3.1 `Exception` 与 `BaseException` 的严格红线

Python 异常继承树把“程序控制与系统退出信号”放在 `BaseException` 下，与常规业务/运行异常 `Exception` 分离：

- **禁止裸 `except:`**：它等价于 `except BaseException:`，会一并捕获 `KeyboardInterrupt`、`SystemExit` 与 `asyncio.CancelledError`。
- **常规业务与顶层兜底捕获最多只到 `Exception`**：即便在 CLI 入口、后台 Worker 或 Web 全局异常中间件做兜底，也应捕获 `Exception` 而非 `BaseException`。
- **何时允许显式捕获 `BaseException` 或其子类**：仅当需要在退出/取消/失败路径执行事务回滚或资源清理后**立即通过裸 `raise` 原样重新抛出**（例如本仓库 [`examples/patterns/sqlite_transactions.py`](../../examples/patterns/sqlite_transactions.py) 的事务上下文在 `except BaseException:` 中回滚后立即 `raise`，以及 [PY-ASY-001](../rules/PY-ASY-001.md) 清理后重抛 `CancelledError`），或在进程顶层入口显式把 `argparse` 抛出的 `SystemExit` 映射为确定退出码（如 [`examples/replenishment/__main__.py`](../../examples/replenishment/__main__.py)）。详细边界见 **[PY-EXC-002](../rules/PY-EXC-002.md)**。

### 3.2 合理捕获范围与精细 `try` 块

1. **尽量缩小 `try` 块覆盖的语句范围**：只包裹真正预期可能抛出该异常的调用（例如只包裹 `json.loads(raw_line)`），不要把 50 行函数体塞进一个 `try...except ValueError:`，以免把下游业务计算的意外 `ValueError` 误判成 JSON 解析错误。
2. **优先捕获具体异常类型**：明确列出 `(OSError, UnicodeDecodeError)` 或 `json.JSONDecodeError`，而不是处处写 `except Exception:`。
3. **利用 `try / except / else / finally` 四段职责**：正常继续执行的逻辑放在 `else:` 中（避免其抛出的异常被同一个 `except` 误捕）；无条件执行的资源释放放在 `finally:` 中，且**不要在 `finally:` 中写 `return`、`break` 或 `continue`**——在 `finally` 里 `return` 会静默吞掉 `try` 块中正在传播的未处理异常！

### 3.3 自定义异常层次与稳定错误分类

不要像部分 Java 代码那样为每个类机械定义成堆无差异的受检异常，也不要全仓一律只抛内置 `ValueError` / `RuntimeError`：

- **公共库与业务域**：定义一个清晰的包根异常（如 `class ReplenishmentError(Exception):`），下面按**调用方需要采取不同恢复动作的类别**细分有限子类（例如 `ReplenishmentParseError`、`OrderValidationError`、`TransientUpstreamError`）。
- **结构化错误码用于协议与批处理边界**：当错误需要跨进程序列化（JSON/HTTP/CLI）或在单次批处理中汇总多条失败记录时，使用 `StrEnum` 定义稳定机器可读错误码（如 [`ImportErrorCode`](../../examples/replenishment/importer.py) 中的 `invalid_json`、`invalid_boxes`），避免下游用正则解析容易变动的英文错误文案。

### 3.4 异常转换与显式异常链（关联 `PY-EXC-001`）

在 `except SomeError as exc:` 中抛出新的领域异常时，必须显式做二选一裁决：

1. **保留原始原因链（默认首选）**：`raise ReplenishmentParseError(...) from exc`。
   - Python 会把新异常的 `__cause__` 设为 `exc`（且 `__suppress_context__ = True`），Traceback 会清晰打印 `The above exception was the direct cause of the following exception:`，同时消费方与日志系统能直接检查 `err.__cause__`。
2. **刻意阻断底层细节默认展示（显式边界脱敏）**：`raise PublicConfigError("invalid configuration") from None`。
   - `from None` 会将新异常的 `__cause__` 设为 `None` 且 `__suppress_context__ = True`，从而抑制默认 Traceback 格式化输出底层异常链；**但需清醒认识：`from None` 不会彻底清除异常对象上的 `__context__` 属性**（Python 内部仍保留引用，显式读取 `err.__context__` 依然可见，详见 [第20章](./20-security-and-configuration.md) 与 [PY-SEC-001](../rules/PY-SEC-001.md)）。
3. **为什么不写裸 `raise DomainError(...)`（`lingxiao-decision`）**：在 `except` 块中省略 `from` 时，Python 语言会自动保留隐式 `__context__` 并将 `__cause__` 置为 `None`——这是 Python 正常的语言语义，**本身并不等同于程序 Bug**。但从工程排障视角，这会让调用方无法仅凭 `__cause__` 区分“有意的领域异常转译”与“异常处理路径中次生抛出的异常”；因此本手册将“异常转换必须显式声明 `from exc` 或 `from None`”确立为**凌霄版工程约定（`lingxiao-decision`）**。完整规范、例外与测试见 **[PY-EXC-001](../rules/PY-EXC-001.md)**。
4. **原地重新抛出**：若不转换类型、只记录或清理后继续传播原异常，直接写 `raise`（不要写 `raise exc`），以保留最干净的原始堆栈帧。

### 3.5 `ExceptionGroup` 与 `except*`（Python 3.11+）

Python 3.11+ 的 `asyncio.TaskGroup` 在子任务出现非取消失败时会取消其他任务并等待收尾。仅含普通异常时抛出 `ExceptionGroup`，包含普通 `Exception` 之外的其他失败时可形成 `BaseExceptionGroup`。单个子任务的 `CancelledError` 不触发这套失败聚合。`KeyboardInterrupt` 和 `SystemExit` 有特殊处理，组收尾后原样重抛。参见 [TaskGroup](https://docs.python.org/3.11/library/asyncio-task.html#task-groups)（2026-12-17 核验）。

- 普通 `except ValueError:` **不会**匹配包装在 `ExceptionGroup` 里的 `ValueError`！
- 应使用 `except* ValueError as eg:` 按子异常类型拆解处理，未匹配的其余子异常会自动继续向上传播；
- 注意同一个 `try` 语句不能混用普通 `except` 与 `except*`。

### 3.6 部分成功、库、CLI 与 Web API 的错误边界分工

| 层次 | 错误表达方式 | 示例 |
| --- | --- | --- |
| 纯库函数（单条操作） | 抛出清晰领域异常（保留 `__cause__`）或返回联合结果类型 | `parse_order_payload_strict` 抛出 `ReplenishmentParseError` |
| 批处理逐行导入 | 文件级失败抛异常；记录级失败收集为 `ImportErrorRecord` 不中断后续合法行 | [`import_replenishment_lines`](../../examples/replenishment/importer.py) |
| CLI 入口 | 捕获顶层边界异常，写简洁错误到 `stderr`，返回稳定退出码（`0`/`1`/`2`） | [`examples/replenishment/__main__.py`](../../examples/replenishment/__main__.py) |
| Web API 入口 | 全局异常处理器把领域异常映射为确定 HTTP 状态码与脱敏错误 JSON，不向客户端暴露原始堆栈 | 详见 [第21章](./21-web-apis-and-frameworks.md) |

---

## 4. 实战案例：底层解析错误转领域异常并保留原因链

对应 [PY-EXC-001](../rules/PY-EXC-001.md)，正反例对照如下：

- **反例源码**：[`fixtures/violations/exception_chain.py`](../../fixtures/violations/exception_chain.py) 中的 `parse_order_payload_loses_cause` 捕获 `json.JSONDecodeError` 后直接 `raise ReplenishmentParseError(...)`，未写 `from exc`。消费者拿到领域异常后检查 `err.__cause__` 得到 `None`，无法区分该异常是否由底层 JSON 语法错误直接引起。
- **正例源码**：[`examples/patterns/core_patterns.py`](../../examples/patterns/core_patterns.py) 中的 `parse_order_payload_strict` 将底层解析错误与字段校验错误通过 `raise ReplenishmentParseError(line_number=..., reason=...) from exc` 转换为携带上下文的领域异常，同时完整保留 `err.__cause__` 为原始 `json.JSONDecodeError` 或 `ValueError`。
- **自动化验证**： [`tests/test_rule_py_exc_001.py`](../../tests/test_rule_py_exc_001.py)（领域异常类型、错误字段、`__cause__` 保留与反例丢失对照）

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| 裸 `except:`（[PY-EXC-002](../rules/PY-EXC-002.md)） | Ruff `E722`（**本仓库根 `pyproject.toml` 已通过 `E7` 规则组启用，并纳入 `tools.check_diagnostics` 精确 AST 跨度验收**） | `except BaseException:` 后漏写 `raise` 吞掉控制信号、或把 `except Exception:` 写成静默吞错 |
| 缺少 `from` 的 `raise`（[PY-EXC-001](../rules/PY-EXC-001.md)） | Ruff `B904`（根仓已启用，已在下游新项目配置模板 [`configs/new-project.pyproject.toml`](../../configs/new-project.pyproject.toml) 启用） | 即使启用 `B904`，工具也无法判断某一边界究竟应该 `from exc` 还是 `from None`，也无法发现 `except Exception: return None` 静默吞错 |
| 领域异常层次、错误码稳定性与 CLI/API 退出码映射 | 静态工具无法判定 | 必须通过异常路径单元测试与评审把关 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-EXC-001](../rules/PY-EXC-001.md) · [PY-EXC-002](../rules/PY-EXC-002.md) · [PY-EXC-003](../rules/PY-EXC-003.md)
- **相关规则**：[PY-ASY-001](../rules/PY-ASY-001.md) · [PY-SEC-001](../rules/PY-SEC-001.md)
- [第10章 日志、上下文与资源生命周期](./10-logging-context-and-resources.md)：避免“记录日志后又重复向上抛出并再次记录”。
- [第14章 异步编程与结构化并发](./14-async-and-structured-concurrency.md)：`TaskGroup`、`ExceptionGroup` 与 `CancelledError`。

---

## 7. 权威来源

- [Python 3.15 Language Reference — The `raise` statement](https://docs.python.org/3.15/reference/simple_stmts.html#the-raise-statement)（`python-language-reference`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — Built-in Exceptions](https://docs.python.org/3.15/builtins/exceptions.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [PEP 654 — Exception Groups and `except*`](https://peps.python.org/pep-0654/)（`pep`，Final，Python 3.11，核验日期：`2026-12-16`）
- [PEP 678 — Enriching Exceptions with Notes](https://peps.python.org/pep-0678/)（`pep`，Final，Python 3.11，核验日期：`2026-12-16`）
- [Ruff Rule B904 — raise-without-from-inside-except](https://docs.astral.sh/ruff/rules/raise-without-from-inside-except/)（`tool-docs`，结合 Ruff 0.17.7 CLI 核验，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 是否存在裸 `except:` 或不恰当的 `except BaseException:`？
2. `except` 块内构造新异常时，是否都明确写了 `from exc`（保留根因）或有正当理由的 `from None`？
3. `finally:` 块中是否绝对不存在会静默吞掉异常的 `return` / `break` / `continue`？
4. `try` 块是否足够窄，避免误捕无关代码抛出的同名内置异常？
5. 使用 `asyncio.TaskGroup` 时，错误处理是否正确使用了 `except*` 而不是无效的普通 `except`？

---

## 补充：常用写法与取舍

没有异常层次时，调用方判断能不能重试只能匹配文案：`if "timeout" in str(e)`。上游把报错改个说法，重试就悄悄失效；更糟的是把校验失败也当瞬时错误重试三遍，支付接口被重复打，账户还可能被风控锁掉。项目里定一个领域异常基类，瞬时失败（超时、限流）和永久失败（校验、权限）在类型上分开，重试只对前者生效；边界层统一捕获基类转响应，内部异常不直达用户。

层次也不是越细越好。每个错误都建一个子类，维护成本不说，调用方也记不住。够用就行：基类加可重试/不可重试的区分，剩下的靠错误码。未知异常默认按不可重试处理、原样往上抛——包装成领域异常时记得 `raise ... from e` 保留原因链，否则排查时只剩一句「处理失败」。编程错误更别包装，让它暴露出来修掉。

相关正式规则：[PY-EXC-003](../rules/PY-EXC-003.md)。
