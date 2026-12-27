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
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Collect per-field/per-row errors for imports and forms; fail fast where continuing is meaningless or unsafe."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "静态检查无法完整判定本规则的业务语义，须配合行为测试与人工评审。",
]
not_covered_en = [
  "Static checks cannot fully judge this rule's semantics; behavior tests and human review are required.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "validate_rows"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "validate_rows_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_val_002_aggregate_errors"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "本手册基于工程风险与可维护性作出的约定，样板见合规正例。"
[agent]
priority = 2
trigger_terms = ["PY-VAL-002", "批量输入校验应聚合报告全部错误，单条命令快速失败", "第8章 类型收窄与输入校验", "校验聚合", "错误聚合", "批量校验", "fail fast 校验", "一次报全部错误", "错误一起报出来", "全部错误汇总", "collect all errors", "校验错误汇总", "快速失败校验"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 批量输入校验应聚合报告全部错误，单条命令快速失败。

1. 导入、表单、批量接口的校验聚合全部字段/行错误后一次返回，用户改一轮而不是挤牙膏式报错。
2. 单条命令、状态转移、安全校验快速失败：第一个错误即停，不继续执行后续步骤。
3. 聚合错误带定位（行号、字段名、原因），上限截断并注明总数，防错误列表本身撑爆响应。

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

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `validate_rows`）。

<!-- sync-code: examples/patterns/extended_rules.py#validate_rows -->
```python
def validate_rows(rows: list[dict[str, object]], *, max_errors: int = 50) -> list[str]:
    """Collect row errors with locations, capped. Ref: PY-VAL-002."""
    errors: list[str] = []
    for i, row in enumerate(rows, start=1):
        sku = row.get("sku")
        if not isinstance(sku, str) or not sku:
            errors.append(f"row {i}: sku must be non-empty str")
        qty = row.get("qty")
        if type(qty) is not int or qty <= 0:
            errors.append(f"row {i}: qty must be positive int")
        if len(errors) >= max_errors:
            errors.append(f"stopped after {max_errors} errors")
            break
    return errors
```

---

## 适用边界与例外

1. 错误间有依赖（前错导致后判无意义）时先报前置错误。
2. 超大批量可流式报告错误文件而非内存聚合。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_val_002_aggregate_errors` 覆盖合规路径与反例差异。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
