# PY-NAM-002 布尔与集合命名应自明：布尔用 is/has/can 前缀，集合用复数

## 规则元数据

```toml
id = "PY-NAM-002"
title_zh = "布尔与集合命名应自明：布尔用 is/has/can 前缀，集合用复数"
title_en = "Name Booleans with is/has/can and Collections in the Plural"
level = "reference"
level_zh = "参考"
chapter_number = 1
chapter_zh = "第1章 命名、布局与格式"
chapter_en = "Chapter 1 · Naming, Layout, and Formatting"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Boolean names read as predicates; collection names are plural; avoid negated boolean names."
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
symbol = "can_checkout"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "checkout_flag_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_nam_002_boolean_naming"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "本手册基于工程风险与可维护性作出的约定，样板见合规正例。"
[agent]
priority = 3
trigger_terms = ["PY-NAM-002", "布尔与集合命名应自明：布尔用 is/has/can 前缀，集合用复数", "第1章 命名、布局与格式", "布尔命名", "is_ 前缀", "布尔值命名", "集合复数命名", "has_ 前缀", "can_ 前缀", "变量名看不懂", "boolean naming"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【参考】** 布尔与集合命名应自明：布尔用 is/has/can 前缀，集合用复数。

1. 布尔变量/属性用 `is_`、`has_`、`can_`、`should_` 前缀，读起来像判断句；避免 `not_ready` 这类否定命名，取反时双重否定极易读错。
2. 集合用复数（`users`、`order_ids`），单元素用单数；字典可带键值提示如 `name_by_id`。
3. 函数名用动词短语，查询不带副作用的函数不以 `update_`/`process_` 命名误导调用方。

---

## 设计理由

1. 名字是每天被读最多的文档。`if user.active:` 还要猜 active 是布尔还是状态枚举，`is_active` 一眼定性。
2. 否定命名在条件取反时最坑：`if not not_ready` 谁看谁愣。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `checkout_flag_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#checkout_flag_unsafe -->
```python
def checkout_flag_unsafe(*, not_disabled: bool, items: int) -> bool:
    """Counterexample for PY-NAM-002: negated boolean, unclear collection."""
    return not_disabled and items > 0
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `can_checkout`）。

<!-- sync-code: examples/patterns/extended_rules.py#can_checkout -->
```python
def can_checkout(*, is_active: bool, item_count: int) -> bool:
    """Predicate-style boolean naming. Ref: PY-NAM-002."""
    return is_active and item_count > 0
```

---

## 适用边界与例外

1. 与外部协议字段同名时保留原名，在内部转换层映射。
2. 数学/算法代码可沿用领域记号，但对外接口仍用自明命名。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_nam_002_boolean_naming` 覆盖合规路径与反例差异。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
