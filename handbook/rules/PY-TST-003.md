# PY-TST-003 边界与异常路径应参数化覆盖：空、零、极值、非法输入各有其例

## 规则元数据

```toml
id = "PY-TST-003"
title_zh = "边界与异常路径应参数化覆盖：空、零、极值、非法输入各有其例"
title_en = "Cover Boundaries and Error Paths with Parametrized Cases: Empty, Zero, Extremes, Invalid Input"
level = "recommended"
level_zh = "推荐"
chapter_number = 19
chapter_zh = "第19章 测试与工程质量门禁"
chapter_en = "Chapter 19 · Testing and Quality Gates"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Parametrize boundary tables including empty/zero/max/invalid cases with independently computed expectations."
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
symbol = "clamp_page_size"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "clamp_page_size_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_tst_003_boundary_table"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "pytest documentation — parametrize"
url = "https://docs.pytest.org/en/stable/how-to/parametrize.html"
kind = "tool-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 2
trigger_terms = ["PY-TST-003", "边界与异常路径应参数化覆盖：空、零、极值、非法输入各有其例", "第19章 测试与工程质量门禁", "参数化测试", "边界测试", "parametrize", "异常路径测试", "边界值测试", "空值和极值", "非法输入测试", "测边界情况", "edge case 测试", "异常情况覆盖"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 边界与异常路径应参数化覆盖：空、零、极值、非法输入各有其例。

1. 纯函数与校验逻辑用参数化表覆盖：正常、空集合、零、负数、极值、非法类型/格式各至少一例，期望值独立写出不由被测代码生成。
2. 异常路径断言异常类型与关键信息，不断言整段易变文案；成功路径同时断言副作用（状态、文件、调用次数）。
3. 新增缺陷先补能复现的失败用例再修，修复后该用例转入回归集。

---

## 设计理由

1. 缺陷集中在边界：空与零、差一、非法输入；只测正常路径等于没测契约。
2. 参数化表让新增边界只加一行，覆盖增长成本最低。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `clamp_page_size_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#clamp_page_size_unsafe -->
```python
def clamp_page_size_unsafe(size: int) -> int:
    """Counterexample for PY-TST-003: no lower bound, zero slips through."""
    return min(size, 100)
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `clamp_page_size`）。

<!-- sync-code: examples/patterns/extended_rules.py#clamp_page_size -->
```python
def clamp_page_size(size: int) -> int:
    """Clamp page size into [1, 100]. Ref: PY-TST-003 boundary example."""
    return max(1, min(size, 100))
```

---

## 适用边界与例外

1. 探索性原型可先测主路径，但合入主干前补边界表。
2. 生成式/属性测试可替代手写极值表，但须固定种子保证可复现。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_tst_003_boundary_table` 覆盖合规路径与反例差异。

---

## 权威来源

- [pytest documentation — parametrize](https://docs.pytest.org/en/stable/how-to/parametrize.html)（`tool-docs`，核验日期：`2026-12-27`）
