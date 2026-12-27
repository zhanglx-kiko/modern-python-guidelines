# 第2章 模块、导入与文档字符串

> **本章关联正式规则**：
> - [PY-MOD-001 公共与可复用模块在导入阶段不得产生不可控的外部副作用](../rules/PY-MOD-001.md)（【强制】）
> - [PY-MOD-002 生产代码禁止通配符导入并应通过 `__all__` 明确公共导出边界](../rules/PY-MOD-002.md)（【强制】，导入排序 `I`、未用导入 `F401`、通配符导入 `F403` 已在根配置启用，导出边界仍需人工判断）
> - [PY-MOD-003 循环导入应通过拆分共享模块或依赖倒置消除，不靠延迟导入掩盖](../rules/PY-MOD-003.md)（【推荐】）

## 1. 本章解决什么工程问题

Python 模块在首次 `import` 时会**顺序执行模块顶层的全部语句**。如果模块组织与导入管理失控，会直接引发五类高频工程事故：

1. **导入即产生不可控副作用**：测试或工具仅仅导入 CLI 或配置模块，就触发了网络连接、读取外部文件、启动线程甚至修改环境变量。
2. **循环导入导致 `ImportError` 或半初始化属性错误**：两个模块在顶层互相导入具体符号，随着导入顺序变化时好时坏，极难复现。
3. **公共导出边界模糊**：调用方从内部子模块直接导入重组符号，或因 `from pkg import *` 意外覆盖局部变量和内置名。
4. **类型注解拖慢启动或制造循环依赖**：仅用于静态类型检查的重量级模块被无条件放在运行时顶层导入。
5. **文档字符串沦为废话或严重过期**：只复述函数名却不说明异常、边界、返回值或副作用。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 的所有包、应用模块与 CLI 工具。
- **版本演进关键事实**：
  - Python `3.11–3.13` 中，若要在类型注解中引用尚未定义的类型或避免仅用于类型的运行时导入，通常配合 `from __future__ import annotations`（PEP 563，已由 PEP 649/749 取代）与 `if TYPE_CHECKING:`。
  - Python `3.14` 起正式实施 [PEP 649](https://peps.python.org/pep-0649/) 与 [PEP 749](https://peps.python.org/pep-0749/)（延迟求值注解与标准库 `annotationlib`），大多数前向引用不再需要字符串化，但若要完全避免运行时导入仅用于类型的外部依赖，仍需配合 `if TYPE_CHECKING:`。
  - Python `3.15` 正式引入 [PEP 810](https://peps.python.org/pep-0810/) 显式延迟导入（`lazy import`）；需要兼容 `Python 3.11–3.14` 的通用源码不得使用 `lazy import` 语法。

---

## 3. 核心工程决策

### 3.1 导入顺序、绝对导入与相对导入

1. **导入分组与排序**：遵循 [PEP 8 导入规范](https://peps.python.org/pep-0008/#imports) 并由 Ruff `I` 规则自动强制排序——依次为 `__future__` 导入、标准库、第三方库、本仓库本地包，组间空一行，避免单行导入多个无关联模块（`import os, sys`）。
2. **默认优先绝对导入**：绝对导入（如 `from examples.replenishment.importer import calculate_units`）在纯文本 Diff、跨目录移动脚本和 AI 检索时都能唯一确定来源，避免歧义。
3. **显式相对导入的合理适用范围**：在同一内聚包内部（如包内 `__init__.py` 重导出同级子模块 `from .importer import ImportReport`），使用单点相对导入可减少重构包名时的改动量；但**禁止**跨越多层目录写出难以追踪的 `from ....legacy.utils import x`，也**禁止**直接用 `python pkg/submod.py` 运行含相对导入的脚本文件（应使用 `python -m pkg.submod`）。
4. **禁止生产代码使用通配符导入**：`from module import *` 会污染当前命名空间，使 Ruff 与人工审查难以判断未定义名称来源，且会静默遮蔽既有变量。

### 3.2 消除循环依赖的架构手段

遇到循环导入时，**不要把把戏式的函数内局部 `import` 当作默认首选**，应先按以下顺序审视依赖方向：

1. **提取共享领域类型/协议模块**：如果模块 A 和模块 B 互相依赖对方定义的数据结构，把共享的 `dataclass`、错误码和 `Protocol` 下沉到无上游依赖的 `models.py` / `contracts.py`。
2. **仅用于静态类型的互相引用使用 `if TYPE_CHECKING:`**：运行时根本不需要对方类对象时，把导入放入 `typing.TYPE_CHECKING` 分支内（同时兼容 3.11 时配合 `from __future__ import annotations`）。
3. **用依赖注入替代硬编码跨层导入**：把协作者通过参数或构造器传入，而不是在底层工具模块里反向导入高层编排模块。
4. **何时允许局部导入**：仅当存在明确的可选依赖（optional dependency，如某功能只有在安装了特定第三方库时才调用）或显著降低 CLI 冷启动耗时的重型子命令模块时，才在函数内部按需导入并写明理由。

### 3.3 严控模块导入时副作用

模块导入阶段应当只做定义（常量、类、函数、日志器对象获取 `logging.getLogger(__name__)`），**不应**在顶层执行以下操作：

- 读写磁盘文件、建表、创建目录或发起网络/数据库 I/O；
- 修改 `sys.path`、`os.environ`、全局 `locale` 或根日志配置 `logging.basicConfig()`；
- 启动后台线程、进程池或事件循环。

**原因**：测试框架 `pytest` 在收集阶段就会导入测试文件及被测模块；任何顶层副作用都会污染测试发现、破坏导入幂等性，并在 `multiprocessing` 的 `spawn`/`forkserver` 启动模式下被每个子进程重复执行。

### 3.4 `__main__` 入口与可复用库逻辑分离

把核心业务函数与命令行解析分离，是 Python 工程可测试性的基本原则：

- 业务逻辑放在普通模块（例如 [`examples/replenishment/importer.py`](../../examples/replenishment/importer.py)），返回结构化对象，不直接 `print()` 或 `sys.exit()`；
- CLI 入口放在包的 `__main__.py`（例如 [`examples/replenishment/__main__.py`](../../examples/replenishment/__main__.py)）或独立 `cli.py`，提供可接收 `argv: Sequence[str] | None = None` 且返回整数退出码的 `main()` 函数；
- 入口保护块仅包含极薄的 `if __name__ == "__main__": raise SystemExit(main())`。

### 3.5 `__all__` 与包公共导出契约

- 在包的 `__init__.py`（如 [`examples/replenishment/__init__.py`](../../examples/replenishment/__init__.py)）或对外公共模块中显式声明 `__all__ = [...]`，既向静态检查器（mypy `no_implicit_reexport`、`strict = true`）清晰表明有意重导出的公共符号，也为文档工具和调用方划定稳定公共 API 面。
- 注意在 `mypy --strict` 下，如果模块 A 从模块 B 导入符号但未写入 `__all__` 也未使用 `from b import X as X` 显式重导出，外部模块从 A 导入该符号会触发 `attr-defined` / 隐式重导出报错。

### 3.6 文档字符串（PEP 257）的工程价值

文档字符串应遵循 [PEP 257](https://peps.python.org/pep-0257/) 的基本结构（三重双引号 `"""..."""`，首行为祈使句摘要，多行时摘要后空一行），但更重要的是**写清调用方关心的契约**：

- **应该写什么**：前置条件与输入边界（例如“拒绝 `bool` 与孤立代理项”）、返回值语义、可能抛出的领域异常、并发/幂等/资源所有权假设、关键退出码契约（参考 [`examples/replenishment/__main__.py`](../../examples/replenishment/__main__.py) 顶部模块文档）。
- **不应该写什么**：不要为一行显而易见的内部辅助函数硬凑冗长的参数类型重复说明（类型已在签名注解中声明，重复写在文档字符串里只会产生漂移）。

---

## 4. 实战案例：导入 CLI 模块意外触发执行 vs 规范入口分离（关联 `PY-MOD-001` / `PY-MOD-002`）

### 4.1 违规写法：顶层副作用破坏测试与复用

对应正式规则 [PY-MOD-001](../rules/PY-MOD-001.md) 与反例模块 [`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（`simulate_import_time_side_effect`），以下片段展示顶层直接解析参数与执行退出带来的后果：

```python
# 教学反例：被任何测试或模块 import 时都会立刻读取 sys.argv 并退出进程
import sys
from pathlib import Path

input_path = Path(
    sys.argv[1]
)  # pytest 导入该模块时直接 IndexError 或误读 pytest 参数！
raw = input_path.read_text(encoding="utf-8")
print(len(raw.splitlines()))
sys.exit(0)
```

当 `pytest` 收集测试或另一个服务尝试复用该模块中的解析逻辑时，模块顶层立刻访问 `sys.argv[1]` 并调用 `sys.exit(0)`，直接导致测试收集崩溃或静默提前退出进程。

### 4.2 规范写法：参考本仓库真实源码

本仓库的补货单样板与第三阶段模块样板将业务核心、公共导出与 CLI 入口明确解耦：

- 导入模块与调用业务函数需要分别验证。下列测试在新解释器首次导入时观察写模式 `open`，并用隔离副本中的顶层写入验证探针。它不排除读取、网络访问或全局状态变化。

> **实测依据** [PY-MOD-001](../rules/PY-MOD-001.md) · [`build_runtime_settings_lazy`](../../examples/patterns/api_and_modules.py) · [`simulate_import_time_side_effect`](../../fixtures/counterexamples/stage3_patterns.py) · [`test_py_mod_001_first_import_writes_no_files`](../../tests/test_stage3_foundations.py)

- 入口模块 [`examples/replenishment/__main__.py`](../../examples/replenishment/__main__.py) 提供 `main(argv: Sequence[str] | None = None) -> int`，仅在 `if __name__ == "__main__": raise SystemExit(main())` 时执行退出，既支持 `python -m examples.replenishment ...`，也支持测试直接传入参数列表调用 `main(["examples/data/mixed.jsonl"])`；
- 包入口 [`examples/replenishment/__init__.py`](../../examples/replenishment/__init__.py) 与 [`examples/patterns/api_and_modules.py`](../../examples/patterns/api_and_modules.py) 通过显式 `__all__` 暴露稳定公共符号（验证测试见 [`tests/test_stage3_foundations.py`](../../tests/test_stage3_foundations.py)）。

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| 导入分组与排序、未用导入、顶层导入位置 | Ruff `I001`、`F401`、`E402`（本仓库已启用） | 导入时是否触发隐藏 I/O 或全局状态修改 |
| 隐式重导出检查 | mypy `strict = true`（含 `no_implicit_reexport`） | 公共 API 导出清单是否符合长期演进边界 |
| `if TYPE_CHECKING:` 语法与类型有效性 | mypy 静态检查 + 实际运行测试 | 过度使用局部导入掩盖糟糕的模块循环依赖 |
| 文档字符串契约准确性 | 仅基础格式工具（如 Ruff `D` 系列，当前未启用）能检查格式 | 文档说明与真实代码契约、异常与边界是否一致 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-MOD-001](../rules/PY-MOD-001.md) · [PY-MOD-002](../rules/PY-MOD-002.md) · [PY-MOD-003](../rules/PY-MOD-003.md)
- [第1章 命名、布局与格式](./01-naming-and-formatting.md)：单下划线内部约定与模块命名。
- [第7章 类型注解与公共接口](./07-type-annotations-and-interfaces.md)：PEP 563 / 649 / 749 注解求值变化与 `TYPE_CHECKING`。
- [第13章 线程、进程与共享状态](./13-threads-processes-and-state.md)：为何 `spawn`/`forkserver` 要求严格保护 `if __name__ == "__main__":`。
- [第17章 项目结构与模块边界](./17-project-structure-and-boundaries.md)：库接口与 CLI 共用业务层的完整结构。

---

## 7. 权威来源

- [Python 3.15 Language Reference — The import system](https://docs.python.org/3.15/reference/import.html)（`python-language-reference`，核验日期：`2026-12-16`）
- [PEP 8 — Imports](https://peps.python.org/pep-0008/#imports)（`pep`，状态：`Active`，核验日期：`2026-12-16`）
- [PEP 257 — Docstring Conventions](https://peps.python.org/pep-0257/)（`pep`，状态：`Active`，核验日期：`2026-12-16`）
- [PEP 649 — Deferred Evaluation Of Annotations Using Descriptors](https://peps.python.org/pep-0649/) 与 [PEP 749 — Implementing PEP 649](https://peps.python.org/pep-0749/)（`pep`，状态：`Final`，Python 3.14，核验日期：`2026-12-16`）
- [PEP 810 — Explicit lazy imports](https://peps.python.org/pep-0810/)（`pep`，Python 3.15，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 新增模块顶层是否存在文件读写、网络请求、环境变量改写或 `logging.basicConfig()` 等导入期副作用？
2. 是否通过下沉公共模型或 `if TYPE_CHECKING:` 解决循环依赖，而不是随处堆砌函数内 `import`？
3. 可执行脚本或 CLI 模块是否拆出了接收 `argv` 且返回退出码的 `main()`，避免顶层直接执行？
4. 对外包的 `__init__.py` 是否明确定义了 `__all__`？
5. 公共函数文档字符串是否记录了输入契约、异常与副作用，而非机械重复参数类型？

---

## 补充：常用写法与取舍

`orders` 引 `billing` 算价，`billing` 又引 `orders` 拿订单类型，循环导入就这么来了。把 import 挪进函数里确实能让程序先跑起来，但环还在：下次加功能还会撞上，而且导入推迟到首次调用，缺依赖、拼写错误这类问题要等第一笔真实请求进来才炸，健康检查全是绿的。先看双方到底共享什么——多半是几个类型、常量或异常，抽到一个谁都不依赖的叶子模块，环自然断了；行为上互相调用的，用 Protocol 把依赖方向倒过来。

延迟导入不是一律禁止。可选依赖（装了才启用的插件）、启动慢的重型库、只在某个子命令里用到的模块，放函数里导入是正当取舍，前提是注释写清原因、缺失时报错能让人照着装。抽叶子模块也有成本：多一个文件、多一层跳转，共享的东西只有一两个常量时可能不值。判断标准就一条：这个延迟是在掩盖结构问题，还是在表达真实的可选性。

相关正式规则：[PY-MOD-003](../rules/PY-MOD-003.md)。
