# PY-MOD-001 公共与可复用模块在导入阶段不得产生不可控的外部副作用

## 规则元数据

```toml
id = "PY-MOD-001"
title_zh = "公共与可复用模块在导入阶段不得产生不可控的外部副作用"
title_en = "Avoid Uncontrolled External Side Effects at Module Import Time"
level = "mandatory"
level_zh = "强制"
chapter_number = 2
chapter_zh = "第2章 模块、导入与文档字符串"
chapter_en = "Chapter 2 · Modules, Imports, and Docstrings"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有业务模块、公共库模块与 CLI 模块（测试收集与多进程 spawn/forkserver 均会导入模块）。"
applicability_en = "Applies across Python 3.11–3.15 to business modules, library modules, and CLI modules imported by callers, test discovery, or multiprocessing workers."
summary_en = "Keep module top-level code free of file/network I/O, global environment/logging mutations, or process exits; defer runtime initialization to explicit functions or `if __name__ == '__main__':` entry points."
verified_date = "2026-12-16"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "Ruff 与 mypy 无法区分模块顶层函数调用是纯常量构造还是触发磁盘/网络/全局状态修改的副作用。",
  "导入安全性必须依赖隔离测试、入口分离设计（`__main__.py`）与人工评审保证。",
]
not_covered_en = [
  "Neither Ruff nor mypy distinguishes pure top-level constant initialization from import-time I/O or global state mutation.",
  "Import safety must be ensured via explicit entry-point separation, isolated unit tests, and code review.",
]

[[examples.compliant]]
path = "examples/patterns/api_and_modules.py"
symbol = "build_runtime_settings_lazy"
description_zh = "将运行时环境变量读取延迟到显式调用的函数中并接收可注入 `Mapping`，导入时不主动读取业务配置。"
description_en = "Defers environment reading to an explicit function taking an injectable `Mapping` without loading business configuration during import."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "simulate_import_time_side_effect"
description_zh = "模拟在初始化/导入阶段立即执行外部 I/O 或改写全局状态的反模式。"
description_en = "Illustrates eager external I/O and global state mutation during module initialization."

[[tests]]
path = "tests/test_stage3_foundations.py"
symbol = "test_py_mod_001_lazy_runtime_settings_vs_import_time_side_effect"
description_zh = "验证显式延迟加载函数按注入配置运行且不依赖隐式导入副作用。"

[[tests]]
path = "tests/test_stage3_foundations.py"
symbol = "test_py_mod_001_first_import_writes_no_files"
description_zh = "新进程首次导入与隔离副本顶层写文件对照。"

[[sources]]
title = "Python 3.15 Language Reference — The import system"
url = "https://docs.python.org/3.15/reference/import.html"
kind = "python-language-reference"
verified_date = "2026-12-16"
note_zh = "官方语言参考说明首次导入模块时按顺序执行模块体顶层代码。"

[[sources]]
title = "Python 3.15 Standard Library — __main__ Top-level code environment"
url = "https://docs.python.org/3.15/library/__main__.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "官方说明可执行入口应通过 `if __name__ == '__main__':` 与可复用模块逻辑隔离。"
[agent]
priority = 1
trigger_terms = ["PY-MOD-001", "公共与可复用模块在导入阶段不得产生不可控的外部副作用", "第2章 模块、导入与文档字符串", "导入副作用", "import side effect", "模块导入执行 I/O", "导入时注册", "import time", "import 就执行", "导入就发请求", "导入时写文件", "模块顶层执行", "导入时连接数据库", "top-level side effect", "一导入就跑"]
preflight_zh = ["列出模块导入阶段可能触发的 I/O、注册、线程和环境读取。", "确认公共模块导入应保持的可重复和可测试边界。"]
required_evidence_zh = ["运行隔离验证，在隔离进程中重复导入并核对文件、网络、线程和注册副作用。", "验证显式初始化入口仍能完成所需注册和失败恢复。"]
stop_conditions_zh = ["导入副作用的所有权或初始化时机不清时停止。", "只在已污染进程中测试而未核对干净导入时不得宣称安全。"]
human_decision_zh = ["需要改变插件注册、全局初始化或导入兼容行为时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 可被其他模块、测试收集器（如 `pytest`）或多进程子进程（`spawn` / `forkserver`）导入的 Python 模块，在模块顶层**不得**执行不可控的外部副作用，包括但不限于：

1. 发起网络/数据库连接、读写外部业务文件或创建外部目录；
2. 修改 `os.environ`、`sys.path`、进程 `locale` 或调用 `logging.basicConfig()` 劫持宿主日志配置；
3. 直接解析 `sys.argv`、启动后台线程/进程池或调用 `sys.exit()`。

所有运行时初始化与任务执行必须封装在显式函数、工厂方法或 `if __name__ == "__main__":` 入口保护块内。

---

## 设计理由

1. **Python 导入即执行顶层语句**：`pytest` 在收集阶段就会导入测试文件及被测模块；任何顶层 I/O、环境变量依赖或 `sys.exit()` 都会直接污染或中断测试收集。
2. **多进程安全前提**：在 Windows/macOS（默认 `spawn`）及 Python 3.14+ Linux（默认 `forkserver`）下，每个工作子进程启动时都会重新导入主模块；顶层副作用会在子进程里被重复触发甚至引发递归拉起进程。
3. **可测试性与复用性**：将配置读取与 I/O 收敛到接收显式参数的纯函数或应用组装入口（Composition Root），可让单元测试零外部依赖快速执行。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `simulate_import_time_side_effect`）。若将此类逻辑直接置于模块顶层，任何仅需引用该模块常量或类型的导入都会立即触发不可控的全局变更。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#simulate_import_time_side_effect -->
```python
def simulate_import_time_side_effect(side_effect_log: list[str]) -> str:
    """Counterexample for PY-MOD-001: triggers external side effect during initialization."""
    side_effect_log.append("eager_io_on_import")
    return "mutated_global_state"
```

---

## 合规正例

显式调用反例只演示全局状态变化。另在新解释器、独立工作目录中首次导入模块，观察 Python 审计事件 `open` 的写标志，并验证隔离副本顶层写入确实触发检测。测试不覆盖任意原生 I/O、网络或所有全局状态。

源码位置：[`examples/patterns/api_and_modules.py`](../../examples/patterns/api_and_modules.py)（函数 `build_runtime_settings_lazy`）。模块顶层仅定义常量、类型与函数；读取外部环境映射的逻辑延迟到显式调用阶段。

<!-- sync-code: examples/patterns/api_and_modules.py#build_runtime_settings_lazy -->
```python
def build_runtime_settings_lazy(
    env: Mapping[str, str],
) -> tuple[str, int]:
    """Read runtime settings lazily when explicitly invoked rather than at import time.

    Ref: PY-MOD-001. Importing this module performs zero file I/O, network calls,
    or environment mutations; callers inject ``env`` explicitly at startup or in tests.
    """
    region = env.get("APP_REGION", "cn-east").strip() or "cn-east"
    raw_workers = env.get("APP_MAX_WORKERS", "4").strip()
    workers = int(raw_workers)
    if workers < 1:
        raise ValueError("APP_MAX_WORKERS must be >= 1")
    return region, workers
```

---

## 适用边界与例外

1. **纯内存只读常量与预编译对象允许在顶层创建**：如 `re.compile(...)`、`Final` 常量、`logging.getLogger(__name__)`（不挂载业务 handler）、不可变映射表等纯内存确定性初始化属于正常做法。
2. **显式受控的声明式注册**：如 Web 路由装饰器或 `pytest` 插件注册钩子，本身以框架声明式收集为目的，但仍不得在注册期执行真实数据库或网络 I/O。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。
- **覆盖边界**：静态工具无法判定顶层函数调用是否访问磁盘、网络或外部进程状态，需结合模块导入测试与代码评审把关。

---

## 对应自动化测试

- [`test_py_mod_001_first_import_writes_no_files`](../../tests/test_stage3_foundations.py) 验证新进程首次导入与隔离副本顶层写文件对照。

- [`tests/test_stage3_foundations.py`](../../tests/test_stage3_foundations.py)（`test_py_mod_001_lazy_runtime_settings_vs_import_time_side_effect`）：验证按注入映射显式加载配置及异常边界，对比急切副作用行为。

---

## 权威来源

- [Python 3.15 Language Reference — The import system](https://docs.python.org/3.15/reference/import.html)（`python-language-reference`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — `__main__`](https://docs.python.org/3.15/library/__main__.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
