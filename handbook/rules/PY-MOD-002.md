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
summary_en = "Never use wildcard imports (`from mod import *`) in production code, and declare explicit `__all__` export lists on public packages/modules so imported helpers do not accidentally become public API."
verified_date = "2026-12-16"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "根仓库 Ruff `F` 规则集已包含 `F403`（`star-import`，模块级通配符导入会被静态拦截），mypy `strict = true` 包含 `no_implicit_reexport`；但工具无法判断某个对外模块的 `__all__` 业务边界是否设计合理，也无法覆盖所有动态重导出场景。",
]
not_covered_en = [
  "Ruff's enabled `F` set includes `F403` (`star-import`) and mypy `strict` includes `no_implicit_reexport`, yet static tools cannot decide whether a package's intended public API surface in `__all__` matches business compatibility commitments.",
]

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
verified_date = "2026-12-16"
note_zh = "PEP 8 明确反对通配符导入，并建议通过 `__all__` 显式声明公共接口。"

[[sources]]
title = "Python 3.15 Language Reference — The import statement (`__all__`)"
url = "https://docs.python.org/3.15/reference/simple_stmts.html#the-import-statement"
kind = "python-language-reference"
verified_date = "2026-12-16"
note_zh = "定义模块 `__all__` 与公共命名空间导出的语言语义。"

[[sources]]
title = "Ruff Rule F403 — undefined-local-with-import-star"
url = "https://docs.astral.sh/ruff/rules/undefined-local-with-import-star/"
kind = "tool-docs"
verified_date = "2026-12-16"
note_zh = "结合 Ruff 0.17.7 核验 `F403` 已随 `F` 组启用（属于模块级导入静态检查）。"
```

---

## 规则正文

**【强制】** 生产代码**禁止**使用通配符导入（`from module import *`）；对外提供包入口（如 `__init__.py`）或有意重导出公共符号的模块，**必须**通过 `__all__`（或在局部显式使用 `from mod import Name as Name`）清晰声明公共导出面。

---

## 设计理由

1. **避免命名空间污染与静默遮蔽**：通配符导入会把目标模块中的未知符号一股脑注入当前作用域，既可能静默覆盖局部函数或内置名称，也让代码阅读者与静态分析工具难以追踪符号来源。
2. **防止内部依赖意外成为外部兼容包袱**：若对外包 `__init__.py` 不定义 `__all__`，调用方可能直接 `from mypkg import json` 依赖了内部顺带导入的标准库或辅助模块；一旦后续重构删掉该导入就会破坏调用方。
3. **对齐静态类型检查器契约**：在 `mypy --strict`（含 `no_implicit_reexport`）与 Pyright 规范下，显式 `__all__` 才能让下游类型检查器认可重导出的公共符号。

---

## 违规反例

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

- **工具映射**：本规则登记为 `coverage = "manual"`，`requires_human_review = true`（说明：根仓库 `pyproject.toml` 已通过 `F` 组启用 Ruff `F403` 且开启 mypy `no_implicit_reexport`，其中 `F403` 仅作用于模块级导入语句，并在下游配置样板验证中实测；本仓库行为测试重点覆盖 `__all__` 导出边界）。

---

## 对应自动化测试

- [`tests/test_stage3_foundations.py`](../../tests/test_stage3_foundations.py)（`test_py_mod_002_explicit_all_exports_boundary`）：验证 `examples.patterns.api_and_modules` 与 `examples.replenishment` 的显式 `__all__` 导出清单与泄露对比。

---

## 权威来源

- [PEP 8 — Imports](https://peps.python.org/pep-0008/#imports)（`pep`，Active，核验日期：`2026-12-16`）
- [Python 3.15 Language Reference — The import statement](https://docs.python.org/3.15/reference/simple_stmts.html#the-import-statement)（`python-language-reference`，核验日期：`2026-12-16`）
- [Ruff Rule F403](https://docs.astral.sh/ruff/rules/undefined-local-with-import-star/)（`tool-docs`，核验日期：`2026-12-16`）
