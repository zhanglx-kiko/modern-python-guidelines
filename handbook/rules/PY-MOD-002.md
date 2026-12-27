# PY-MOD-002 生产代码禁止通配符导入并应通过 `__all__` 明确公共导出边界

## 规则元数据

```toml
id = "PY-MOD-002"
title_zh = "生产代码禁止通配符导入并应通过 `__all__` 明确公共导出边界"
title_en = "Forbid Wildcard Imports in Production Code and Declare Explicit `__all__` Exports"
level = "mandatory"
level_zh = "强制"
chapter_number = 2
chapter_zh = "第2章 模块、导入与文档字符串"
chapter_en = "Chapter 2 · Modules, Imports, and Docstrings"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有生产源码、对外包 `__init__.py` 及需要重导出公共符号的模块。"
applicability_en = "Applies across Python 3.11–3.15 to all production modules, package `__init__.py` entry points, and re-exporting public modules."
summary_en = "Never use wildcard imports in production code. Declare public exports in `__all__` or mark individual re-exports with `from mod import Name as Name`. Use `__all__` to specify which names a wildcard import selects."
verified_date = "2026-12-26"

[automation]
coverage = "partial"
requires_human_review = true
not_covered_zh = [
  "根仓库 Ruff `F` 规则集已包含 `F403`（`star-import`，模块级通配符导入会被静态拦截），mypy `strict = true` 包含 `no_implicit_reexport`；但工具无法判断某个对外模块的 `__all__` 业务边界是否设计合理，也无法覆盖所有动态重导出场景。",
]
not_covered_en = [
  "Ruff's enabled `F` set includes `F403` (`star-import`) and mypy `strict` includes `no_implicit_reexport`, yet static tools cannot decide whether a package's intended public API surface in `__all__` matches business compatibility commitments.",
]

[[automation.tools]]
tool = "ruff"
codes = ["F403"]
config_status = "configured"
diagnostic_fixture = "fixtures/violations/star_import.py"
diagnostic_symbol = "math"
diagnostic_location = "star_import"
expected_count = 1
scope_note_zh = "Ruff 0.17.7 F403 按导入来源核对模块顶层的通配符导入语句。"
scope_note_en = "Ruff 0.17.7 F403 Checks a top-level wildcard import from the specified module."

[[examples.compliant]]
path = "examples/patterns/api_and_modules.py"
symbol = "list_explicit_public_exports"
description_zh = "要求对外模块显式声明字符串序列 `__all__`，明确区分公共导出符号与内部导入依赖。"
description_en = "Requires public modules to declare an explicit `__all__` sequence separating public symbols from imported helpers."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "inspect_public_exports_without_all"
description_zh = "缺少 `__all__` 时，模块内顺带导入的 `json`、`Path` 等非下划线名称会被误视为公共导出成员。"
description_en = "Shows how omitting `__all__` leaks imported helper modules (`json`, `Path`) into the implicit public namespace."

[[tests]]
path = "tests/test_stage3_foundations.py"
symbol = "test_py_mod_002_explicit_all_exports_boundary"
description_zh = "验证公共包 `__all__` 仅导出预期符号而不泄露内部导入模块，并拒绝缺少 `__all__` 的命名空间。"

[[sources]]
title = "PEP 8 — Imports & Public and Internal Interfaces"
url = "https://peps.python.org/pep-0008/#imports"
kind = "pep"
verified_date = "2026-12-18"
note_zh = "PEP 8 明确反对通配符导入，并建议通过 `__all__` 显式声明公共接口。"

[[sources]]
title = "Python 3.15 Language Reference — The import statement (`__all__`)"
url = "https://docs.python.org/3.15/reference/simple_stmts.html#the-import-statement"
kind = "python-language-reference"
verified_date = "2026-12-18"
note_zh = "定义模块 `__all__` 与公共命名空间导出的语言语义。"

[[sources]]
title = "Ruff Rule F403 — star-import"
url = "https://docs.astral.sh/ruff/rules/star-import/"
kind = "tool-docs"
verified_date = "2026-12-26"
note_zh = "结合 Ruff 0.17.7 核验 `F403` 已随 `F` 组启用（属于模块级导入静态检查）。"

[[sources]]
title = "mypy — --no-implicit-reexport"
url = "https://mypy.readthedocs.io/en/stable/command_line.html#cmdoption-mypy-no-implicit-reexport"
kind = "tool-docs"
verified_date = "2026-12-18"
note_zh = "mypy 2.4.1 在本仓库配置下接受列入 `__all__` 的导入名和显式同名重导出。"
[agent]
priority = 1
trigger_terms = ["PY-MOD-002", "生产代码禁止通配符导入并应通过 `__all__` 明确公共导出边界", "第2章 模块、导入与文档字符串", "通配符导入", "import *", "__all__", "公共导出", "模块 API", "import 星号", "星号导入", "导入了啥不清楚", "wildcard import", "名字被覆盖导入", "导出边界不清", "公共接口导出"]
preflight_zh = ["确定模块公共导出集合和内部符号边界。", "核对调用方是否依赖隐式导出或导入顺序。"]
required_evidence_zh = ["运行隔离验证，检查通配符导入、__all__ 和实际 import 行为。", "用公共调用方和内部符号对照验证导出变更影响。"]
stop_conditions_zh = ["下游依赖或公共导出边界不清时停止删除或重命名。", "只看源码而未运行实际导入时不得宣称导出稳定。"]
human_decision_zh = ["需要改变公共导出、弃用符号或包级 API 时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 生产代码**禁止**使用通配符导入（`from module import *`）；对外提供包入口（如 `__init__.py`）或有意重导出公共符号的模块，**必须**通过 `__all__`（或在局部显式使用 `from mod import Name as Name`）清晰声明公共导出面。

---

## 设计理由

1. **避免命名空间污染与静默遮蔽**：通配符导入会把目标模块中的未知符号一股脑注入当前作用域，既可能静默覆盖局部函数或内置名称，也让代码阅读者与静态分析工具难以追踪符号来源。
2. **明确公共接口**。模块定义了 `__all__` 时，`from mypkg import *` 只导入清单中的名称。显式的 `from mypkg import json` 仍可能访问绑定在模块上的 `json`，因此不要把 `__all__` 当作访问控制。
3. **声明有意重导出的符号**。本仓库的 mypy 配置启用了 `no_implicit_reexport`。将导入的 `Name` 列入 `__all__`，或写成 `from mod import Name as Name`，都能向 mypy 表明有意重导出。后一种写法本身不会限制通配符导入的范围。

---

## 违规反例

[模块级静态反例](../../fixtures/violations/star_import.py)使用 `from math import *`。`F403` 定位到整个导入语句。下面的行为反例单独验证导出边界。

源码位置：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `inspect_public_exports_without_all`）。省略 `__all__` 时，命名空间内所有非下划线导入（如 `json`、`Path`）都会与真正对外符号混在一起。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#inspect_public_exports_without_all -->
```python
def inspect_public_exports_without_all(module_dict: Mapping[str, object]) -> list[str]:
    """Counterexample for PY-MOD-002: without ``__all__``, imported helpers leak publicly."""
    return sorted(name for name in module_dict if not name.startswith("_"))
```

---

## 合规正例

源码位置：[`examples/patterns/api_and_modules.py`](../../examples/patterns/api_and_modules.py)（函数 `list_explicit_public_exports` 与模块顶部 `__all__` 声明；另见 [`examples/replenishment/__init__.py`](../../examples/replenishment/__init__.py)）。

<!-- sync-code: examples/patterns/api_and_modules.py#list_explicit_public_exports -->
```python
def list_explicit_public_exports(
    module_globals: Mapping[str, object],
) -> tuple[str, ...]:
    """Return explicitly declared ``__all__`` exports from a public module namespace.

    Ref: PY-MOD-002. Public packages and re-exporting modules should declare
    ``__all__`` explicitly so callers and static checkers (mypy
    ``no_implicit_reexport``) know the intended public API surface without
    leaking imported helper modules or relying on wildcard imports.
    """
    raw_all = module_globals.get("__all__")
    if not isinstance(raw_all, (list, tuple)) or not all(
        isinstance(item, str) for item in raw_all
    ):
        raise ValueError("public module must declare __all__ as a sequence of strings")
    return tuple(raw_all)
```

---

## 适用边界与例外

1. **交互式 REPL 探索**：在临时交互式调试终端中可使用通配符导入，但不应提交进正式源码仓库。
2. **纯内部实现子模块**：仅供包内部使用的单下划线模块（如 `tools/_common.py`）通常不作为外部稳定 API，可不强制每个内部子模块都维护 `__all__`，但包顶层公开入口应保持明确导出清单。

---

## 检查工具与覆盖边界

- 根仓库已启用 Ruff `F403`，覆盖范围为 `partial`。按导入来源核对模块顶层的通配符导入语句。行为测试与人工评审仍须执行。

---

## 对应自动化测试

- [`tests/test_stage3_foundations.py`](../../tests/test_stage3_foundations.py)（`test_py_mod_002_explicit_all_exports_boundary`）：验证 `examples.patterns.api_and_modules` 与 `examples.replenishment` 的显式 `__all__` 导出清单与泄露对比。

---

## 权威来源

- [PEP 8 — Imports](https://peps.python.org/pep-0008/#imports)（`pep`，Active，核验日期：`2026-12-18`）
- [Python 3.15 Language Reference — The import statement](https://docs.python.org/3.15/reference/simple_stmts.html#the-import-statement)（`python-language-reference`，核验日期：`2026-12-18`）
- [Ruff Rule F403 — star-import](https://docs.astral.sh/ruff/rules/star-import/)（`tool-docs`，核验日期：`2026-12-26`）
- [mypy — `--no-implicit-reexport`](https://mypy.readthedocs.io/en/stable/command_line.html#cmdoption-mypy-no-implicit-reexport)（`tool-docs`，核验日期：`2026-12-18`）
