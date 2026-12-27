# PY-TYP-003 用 Literal、Final、NewType 把取值域与标识类型写进类型

## 规则元数据

```toml
id = "PY-TYP-003"
title_zh = "用 Literal、Final、NewType 把取值域与标识类型写进类型"
title_en = "Encode Value Domains and Identifier Types with Literal, Final, and NewType"
level = "reference"
level_zh = "参考"
chapter_number = 7
chapter_zh = "第7章 类型注解与公共接口"
chapter_en = "Chapter 7 · Type Annotations and Public Interfaces"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Literal for closed value sets, Final for constants, NewType to stop mixing up same-shaped IDs."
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
symbol = "status_label"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "status_label_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_typ_003_literal_status"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Typing Specification"
url = "https://typing.python.org/en/latest/spec/"
kind = "typing-spec"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 3
trigger_terms = ["PY-TYP-003", "用 Literal、Final、NewType 把取值域与标识类型写进类型", "第7章 类型注解与公共接口", "Literal 类型", "NewType", "Final 常量", "类型别名", "字面量类型", "只能取几个值", "强类型 ID", "用户 ID 类型", "Literal 取值", "Final 不可变"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【参考】** 用 Literal、Final、NewType 把取值域与标识类型写进类型。

1. 取值集合封闭时用 `Literal["open", "done"]`，拼错在静态检查期就暴露，不等运行时。
2. 模块常量标 `Final`，防误改也防误读为可配置项。
3. 同为 str/int 的不同标识（用户 ID、订单 ID）用 `NewType` 区分，传错参数静态检查直接拦。

---

## 设计理由

1. 这些都是零运行时成本的护栏：`Literal` 拦拼写，`NewType` 拦张冠李戴——后者在真实项目里一点不少见。
2. 类型写清取值域，读代码的人不用去翻校验逻辑。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `status_label_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#status_label_unsafe -->
```python
def status_label_unsafe(status: str) -> str:
    """Counterexample for PY-TYP-003: any string accepted, typos slip."""
    return {"open": "待支付", "paid": "已支付"}.get(status, "未知")
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `status_label`）。

<!-- sync-code: examples/patterns/extended_rules.py#status_label -->
```python
def status_label(status: OrderStatus) -> str:
    """Closed value set checked statically. Ref: PY-TYP-003."""
    return {"open": "待支付", "paid": "已支付", "shipped": "已发货"}[status]
```

---

## 适用边界与例外

1. 取值来自外部配置/动态扩展时不用 Literal 锁死，改运行时校验。
2. 内部小脚本可省略 NewType，公共接口优先。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_typ_003_literal_status` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Typing Specification](https://typing.python.org/en/latest/spec/)（`typing-spec`，核验日期：`2026-12-27`）
