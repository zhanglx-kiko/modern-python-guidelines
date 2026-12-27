# PY-OBJ-002 判空必须使用 `is None` / `is not None` 且避免以真值测试混淆 `None`、`0` 与空容器

## 规则元数据

```toml
id = "PY-OBJ-002"
title_zh = "判空必须使用 `is None` / `is not None` 且避免以真值测试混淆 `None`、`0` 与空容器"
title_en = "Use `is None` / `is not None` for None Checks and Avoid Truthiness Confusion with `0` or Empty Containers"
level = "mandatory"
level_zh = "强制"
chapter_number = 3
chapter_zh = "第3章 对象模型、数据类型与引用语义"
chapter_en = "Chapter 3 · Object Model, Data Types, and Reference Semantics"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有 `None` 身份判断及需要区分“未提供（None）”与“合法零值/空串/空容器”的业务边界。"
applicability_en = "Applies across Python 3.11–3.15 to every `None` check and every boundary distinguishing omitted (`None`) from valid zero or empty values."
summary_en = "Always compare against `None` with `is None` / `is not None` (Ruff `E711`, already active via `E7`), and avoid truthiness fallbacks (`x or default`) whenever `0`, `\"\"`, or `[]` are valid distinct inputs."
verified_date = "2026-12-16"

[automation]
coverage = "partial"
requires_human_review = true
not_covered_zh = [
  "Ruff `E711` 仅拦截显式的 `== None` / `!= None` 语法比较，无法识别用 `limit or default_limit` 或 `if not value:` 静默覆盖合法 `0`、`\"\"` 或 `[]` 的逻辑缺陷。",
  "涉及需要区分“省略参数”与“显式传 None”的哨兵设计，仍需依赖行为测试与人工评审。",
]
not_covered_en = [
  "Ruff `E711` only catches explicit `== None` / `!= None` comparisons and cannot detect truthiness bugs like `limit or default_limit` that overwrite valid `0`, `\"\"`, or `[]` values.",
  "Sentinel designs distinguishing omitted arguments from explicit `None` require behavioral tests and code review.",
]

[[automation.tools]]
tool = "ruff"
codes = ["E711"]
config_status = "configured"
diagnostic_fixture = "fixtures/violations/none_comparison.py"
diagnostic_symbol = "is_missing_sku_violation"
diagnostic_location = "none_comparison"
expected_count = 1
scope_note_zh = "Ruff `E711`（`none-comparison`）通过根仓库 `pyproject.toml` 既有 `E7` 规则组生效，可精确拦截 `== None` / `!= None` 比较（不覆盖 `x or default` 真值混淆）。"
scope_note_en = "Ruff `E711` (`none-comparison`) is active via the existing `E7` selection in root `pyproject.toml`, catching `== None` / `!= None` comparisons (does not cover `x or default` truthiness bugs)."

[[examples.compliant]]
path = "examples/patterns/api_and_modules.py"
symbol = "resolve_optional_limit"
description_zh = "使用显式 `if limit is None:` 判断缺省，完整保留合法边界值 `0`。"
description_en = "Uses explicit `if limit is None:` so a valid `0` limit is preserved."

[[examples.compliant]]
path = "examples/patterns/api_and_modules.py"
symbol = "resolve_patch_value"
description_zh = "resolve_patch_value 用私有哨兵区分 PATCH 字段没传与显式 null：没传保持原值，null 清空。"
description_en = "resolve_patch_value uses a private sentinel to distinguish an omitted PATCH field from explicit null: omitted keeps, null clears."

[[examples.violations]]
path = "fixtures/violations/none_comparison.py"
symbol = "is_missing_sku_violation"
description_zh = "使用 `sku == None` 触发 Ruff `E711` 静态诊断。"
description_en = "Uses `sku == None`, caught statically by Ruff `E711`."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "resolve_limit_truthy_bug"
description_zh = "使用 `limit or default_limit` 绕过 `E711` 静态检查，却把合法输入 `0` 静默替换成默认值。"
description_en = "Bypasses Ruff `E711` via `limit or default_limit`, silently replacing explicit `0` with `default_limit`."

[[tests]]
path = "tests/test_stage3_foundations.py"
symbol = "test_py_obj_002_is_none_preserves_zero_and_static_fixture_executes"
description_zh = "验证 `is None` 保留合法 `0`、反例 `limit or default` 吞掉 `0`，并配合 `E711` 夹具构成静动态双层证明。"

[[tests]]
path = "tests/test_stage3_foundations.py"
symbol = "test_py_obj_002_overloaded_equality_does_not_mean_absence"
description_zh = "字符串子类重载相等运算不影响身份判断。"

[[sources]]
title = "PEP 8 — Programming Recommendations (Comparisons to singletons like None)"
url = "https://peps.python.org/pep-0008/#programming-recommendations"
kind = "pep"
verified_date = "2026-12-16"
note_zh = "PEP 8 明确要求与 `None` 比较始终使用 `is` 或 `is not`，不使用等号运算符。"

[[sources]]
title = "Python 3.15 Standard Library — Truth Value Testing"
url = "https://docs.python.org/3.15/builtins/stdtypes.html#truth-value-testing"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "明确 `None`、`0`、`0.0`、`\"\"` 与空容器在布尔上下文中均为假值。"

[[sources]]
title = "Ruff Rule E711 — none-comparison"
url = "https://docs.astral.sh/ruff/rules/none-comparison/"
kind = "tool-docs"
verified_date = "2026-12-16"
note_zh = "结合 Ruff 0.17.7 核实 `E711` 已由根配置 `E7` 组启用及精确诊断跨度。"
[agent]
priority = 1
trigger_terms = ["第3章 对象模型、数据类型与引用语义", "PY-OBJ-002", "判空必须使用 `is None` / `is not None` 且避免以真值测试混淆 `None`、`0` 与空容器", "判空", "is None", "truthiness", "空列表与 None", "零值", "显式空值", "缺失值", "missing key", "explicit None", "set to None", "null", "显式 null", "省略与显式空值", "omitted vs null", "missing vs null", "PATCH null", "清空字段", "真值判断", "falsy 值", "None 还是 0", "传 0 被忽略", "空字符串算空", "or 默认值"]
preflight_zh = ["区分 None、0、False、空字符串和空容器在业务中的不同含义。", "确认接口允许的缺省值和显式空值契约。"]
required_evidence_zh = ["用 None、0、False、空字符串、空列表和非空值运行真值表对照。", "核对数据库、JSON 和 HTTP 边界的缺省与显式空值。"]
stop_conditions_zh = ["缺省、空值和零值语义无法确认时停止。", "只用 truthiness 测试而未覆盖边界值时不得宣称判空正确。"]
human_decision_zh = ["需要改变公共参数或数据格式的空值语义时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 与单例 `None` 进行比较时，**必须**使用身份运算符 `is None` 或 `is not None`，禁止使用 `== None` / `!= None`；当业务语义需要区分“缺省 `None`”与“合法的 `0`、空字符串 `""` 或空容器 `[]`”时，**必须**使用显式 `is None` 判断，禁止使用 `value or default` 或裸 `if not value:` 合并处理。PATCH 这类要区分“字段没传”和“字段传了显式 null”的场景，用私有哨兵对象（如 `_MISSING = object()`）作缺省标记：没传保持原值，显式 null 表示清空，两者不能合并成一个 `None` 默认值。

---

## 设计理由

1. **`==` 可被自定义 `__eq__` 劫持或产生异常语义**：对于自定义对象、ORM 查询表达式或第三方代理对象，`obj == None` 调用的是 `__eq__` 而非身份比较，可能返回非预期布尔值甚至表达式对象；而 `None` 是全局唯一单例，`is None` 始终执行快速确定的身份检查。
2. **真值回退静默抹杀合法边界值**：`0`（如配额上限为 0、折扣率为 0）、`""` 与调用方显式传入的 `[]` 在 Python 中都是假值；写成 `limit or 100` 会把合法的 `0` 静默篡改为 `100`（同类问题也见 [PY-FUN-001](./PY-FUN-001.md)）。

---

## 违规反例

静态违规夹具：[`fixtures/violations/none_comparison.py`](../../fixtures/violations/none_comparison.py)（函数 `is_missing_sku_violation`），触发根配置既有 `E7` 组内的 Ruff `E711`：

<!-- sync-code: fixtures/violations/none_comparison.py#is_missing_sku_violation -->
```python
def is_missing_sku_violation(sku: str | None) -> bool:
    """Intentional violation of PY-OBJ-002: uses ``== None`` instead of ``is None``."""
    return sku == None
```

运行期逻辑反例：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `resolve_limit_truthy_bug`），通过 Ruff 与 mypy 零告警，但在 `limit = 0` 时错误返回 `default_limit`：

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#resolve_limit_truthy_bug -->
```python
def resolve_limit_truthy_bug(limit: int | None, *, default_limit: int = 100) -> int:
    """Counterexample for PY-OBJ-002: ``limit or default_limit`` silently replaces ``0``."""
    return limit or default_limit
```

---

## 合规正例

源码位置：[`examples/patterns/api_and_modules.py`](../../examples/patterns/api_and_modules.py)（函数 `resolve_optional_limit`）。显式使用 `if limit is None:` 区分缺省与合法边界 `0`。

<!-- sync-code: examples/patterns/api_and_modules.py#resolve_optional_limit -->
```python
def resolve_optional_limit(limit: int | None, *, default_limit: int = 100) -> int:
    """Resolve an optional numeric limit using explicit ``is None`` identity checks.

    Ref: PY-OBJ-002. Preserves an explicit ``0`` limit instead of misclassifying
    falsy ``0`` as omitted via ``limit or default_limit``.
    """
    if limit is None:
        return default_limit
    if type(limit) is not int or limit < 0:
        raise ValueError("limit must be a non-negative int")
    return limit
```

PATCH 场景区分省略与显式 null 的写法：

<!-- sync-code: examples/patterns/api_and_modules.py#resolve_patch_value -->
```python
def resolve_patch_value(
    payload: Mapping[str, object], field: str, current: object
) -> object:
    """PATCH semantics: omitted keeps current, explicit None clears. Ref: PY-OBJ-002.

    A private sentinel distinguishes "field not sent" from "field sent as
    null"; using None as the default would merge the two.
    """
    value = payload.get(field, _MISSING)
    if value is _MISSING:
        return current
    return value
```

---

## 适用边界与例外

1. **特定 DSL / ORM 表达式构造例外**：例如 SQLAlchemy 2.0 中 `Column == None`（或官方推荐的 `.is_(None)`）用于生成 SQL `IS NULL` 表达式；即便在 SQLAlchemy 中也优先推荐 `.is_(None)` 避免与 Ruff `E711` 冲突。
2. **仅判断已知集合是否非空**：若变量类型已确定为 `list[T]`（不可为 `None`）且意图就是判断非空，写成 `if errors:` 符合 Python 惯用法且清晰无歧义。

---

## 检查工具与覆盖边界

- **局部自动覆盖（`partial`）**：Ruff `E711`（随根配置既有的 `E7` 启用，非本轮新增开关）已接入 `tools.check_diagnostics` 精确 AST 跨度验收，可靠拦截 `== None` / `!= None`。
- **无法覆盖的盲区**：`limit or default_limit` 与 `if not value:` 吞掉 `0`/`[]` 的业务缺陷必须依靠行为测试与评审拦截。

---

## 对应自动化测试

- [`test_py_obj_002_overloaded_equality_does_not_mean_absence`](../../tests/test_stage3_foundations.py) 验证字符串子类重载相等运算不影响身份判断。

- [`tests/test_stage3_foundations.py`](../../tests/test_stage3_foundations.py)（`test_py_obj_002_is_none_preserves_zero_and_static_fixture_executes`）及 `tools.check_diagnostics` 对 `fixtures/violations/none_comparison.py` 的 `E711` 精确跨度验证。

---

## 权威来源

- [PEP 8 — Programming Recommendations](https://peps.python.org/pep-0008/#programming-recommendations)（`pep`，Active，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — Truth Value Testing](https://docs.python.org/3.15/builtins/stdtypes.html#truth-value-testing)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Ruff Rule E711](https://docs.astral.sh/ruff/rules/none-comparison/)（`tool-docs`，核验日期：`2026-12-16`）
