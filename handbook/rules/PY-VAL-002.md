# PY-VAL-002 批量输入校验应聚合报告全部错误，单条命令快速失败

## 规则元数据

```toml
id = "PY-VAL-002"
title_zh = "批量输入校验应聚合报告全部错误，单条命令快速失败"
title_en = "Aggregate Validation Errors for Batch Input; Fail Fast for Single Commands"
level = "recommended"
level_zh = "推荐"
chapter_number = 8
chapter_zh = "第8章 类型收窄与输入校验"
chapter_en = "Chapter 8 · Type Narrowing and Input Validation"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "导入、表单、批量接口这类一次进来很多条的校验；单条命令和安全校验反过来要快速失败。"
applicability_en = "Validation of bulk input — imports, forms, batch APIs; single commands and security checks fail fast instead."
summary_en = "Collect per-field/per-row errors for imports and forms; fail fast where continuing is meaningless or unsafe."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具判断不了错误之间有没有依赖、聚合到多少条该截断，流式还是内存聚合看数据量。",
]
not_covered_en = [
  "Tools cannot tell whether errors depend on each other or where to cap aggregation; streaming vs in-memory depends on volume.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "validate_rows"
description_zh = "validate_rows 把每行的 sku 和 qty 问题都收齐再返回，还带行号；超限截断时注明一共多少条，恰好到上限不算截断。"
description_en = "validate_rows collects every row's sku and qty problems with row numbers; truncation notes the real total, and exactly hitting the cap is not truncation."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "apply_single_command"
description_zh = "单条命令快速失败，校验不过状态纹丝不动。"
description_en = "Single command: fail fast, nothing half-applied."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "validate_rows_unsafe"
description_zh = "validate_rows_unsafe 撞到第一行错就返回，用户改一轮导一次，挤牙膏式报错。"
description_en = "validate_rows_unsafe returns at the first bad row, forcing users into fix-one-reimport-one cycles."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "apply_single_command_unsafe"
description_zh = "先改状态再校验，失败了也已经改了一半。"
description_en = "Counterexample for PY-VAL-002: state touched before validation."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_val_002_aggregate_errors"
description_zh = "多行多错一次全报出来（含 bool 冒充 int 的 qty），反例只报第一条，超限时有截断提示。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "凌霄版约定：批量聚合、单条快速失败，错误带定位且有上限，是本手册的校验分工。"
[agent]
priority = 2
trigger_terms = ["第8章 类型收窄与输入校验", "PY-VAL-002", "批量输入校验应聚合报告全部错误，单条命令快速失败", "校验聚合", "错误聚合", "批量校验", "fail fast 校验", "一次报全部错误", "错误一起报出来", "全部错误汇总", "collect all errors", "校验错误汇总", "快速失败校验"]
preflight_zh = ["先分清这是批量输入还是单条命令：前者聚合全报，后者第一个错就停、不继续执行。", "错误之间有没有依赖先想清，前置错误会让后面的判断没意义时先报前置的。"]
required_evidence_zh = ["一份多行多错的样本在测试里一次返回全部错误，每条带行号字段名和原因，总数有上限截断。", "单条命令的非法输入在产生副作用前就停下，没有半执行状态。"]
stop_conditions_zh = ["批量大到错误列表本身会撑爆内存或响应时停下，先定流式错误文件方案再写。"]
human_decision_zh = ["错误上限截到多少、部分成功算不算导入成功，由负责人结合业务定。"]
```

---

## 规则正文

**【推荐】** 批量输入校验应聚合报告全部错误，单条命令快速失败。

1. 导入、表单、批量接口的校验聚合全部字段/行错误后一次返回，用户改一轮而不是挤牙膏式报错。
2. 单条命令、状态转移、安全校验快速失败：第一个错误即停，不继续执行后续步骤。
3. 聚合错误带定位（行号、字段名、原因），上限截断并注明总数，防错误列表本身撑爆响应。截断上限本身要校验（至少 1），恰好报满上限不算截断、别误报；纯空白字符串按空值处理。

---

## 设计理由

1. 导入一万行只报第一行错，用户修十轮还导不进去，这是最常见的体验事故之一。
2. 反过来，支付类命令聚合错误继续跑只会扩大损失面。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `validate_rows_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#validate_rows_unsafe -->
```python
def validate_rows_unsafe(rows: list[dict[str, object]]) -> list[str]:
    """Counterexample for PY-VAL-002: stops at the first error."""
    for i, row in enumerate(rows, start=1):
        if not isinstance(row.get("sku"), str):
            return [f"row {i}: sku must be str"]
    return []
```

<!-- sync-code: fixtures/counterexamples/extended_rules.py#apply_single_command_unsafe -->
```python
def apply_single_command_unsafe(state: dict[str, int], key: str, qty: int) -> None:
    """Counterexample for PY-VAL-002: state touched before validation."""
    state[key] = state.get(key, 0) + qty
    if qty <= 0:
        raise ValueError("qty must be positive")
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `validate_rows`）。

<!-- sync-code: examples/patterns/extended_rules.py#validate_rows -->
```python
def validate_rows(rows: list[dict[str, object]], *, max_errors: int = 50) -> list[str]:
    """Collect row errors with locations, capped. Ref: PY-VAL-002.

    Every row is checked so the truncation note can report the real
    total; exactly hitting ``max_errors`` is not truncation.
    """
    if type(max_errors) is not int or max_errors < 1:
        raise ValueError("max_errors must be a positive int")
    errors: list[str] = []
    total = 0
    for i, row in enumerate(rows, start=1):
        sku = row.get("sku")
        if not isinstance(sku, str) or not sku.strip():
            total += 1
            if len(errors) < max_errors:
                errors.append(f"row {i}: sku must be non-blank str")
        qty = row.get("qty")
        if type(qty) is not int or qty <= 0:
            total += 1
            if len(errors) < max_errors:
                errors.append(f"row {i}: qty must be positive int")
    if total > max_errors:
        errors.append(f"stopped: showing {max_errors} of {total} errors")
    return errors
```

<!-- sync-code: examples/patterns/extended_rules.py#apply_single_command -->
```python
def apply_single_command(state: MutableMapping[str, int], key: str, qty: int) -> None:
    """Single command: fail fast, nothing half-applied. Ref: PY-VAL-002.

    Aggregation is for batch input; one command stops at the first
    problem before touching state.
    """
    if not key.strip():
        raise ValueError("key must be non-blank")
    if type(qty) is not int or qty <= 0:
        raise ValueError("qty must be a positive int")
    state[key] = state.get(key, 0) + qty
```

---

## 适用边界与例外

1. 错误间有依赖（前错导致后判无意义）时先报前置错误。
2. 超大批量可流式报告错误文件而非内存聚合。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具判断不了错误之间有没有依赖、聚合到多少条该截断，流式还是内存聚合看数据量。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_val_002_aggregate_errors`：多行多错一次全报出来（含 bool 冒充 int 的 qty），反例只报第一条，超限时有截断提示。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
