# PY-CLS-003 优先组合与 Protocol 接口，深继承层级须有明确理由

## 规则元数据

```toml
id = "PY-CLS-003"
title_zh = "优先组合与 Protocol 接口，深继承层级须有明确理由"
title_en = "Prefer Composition and Protocol Interfaces; Deep Inheritance Needs Justification"
level = "recommended"
level_zh = "推荐"
chapter_number = 6
chapter_zh = "第6章 类、数据模型与组合设计"
chapter_en = "Chapter 6 · Classes, Data Models, and Composition"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Compose behavior from small objects; depend on Protocol shapes instead of concrete base classes."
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
symbol = "total_with_pricer"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "BasePricerUnsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_cls_003_protocol_composition"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Typing Specification — Protocols"
url = "https://typing.python.org/en/latest/spec/protocol.html"
kind = "typing-spec"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 2
trigger_terms = ["PY-CLS-003", "优先组合与 Protocol 接口，深继承层级须有明确理由", "第6章 类、数据模型与组合设计", "组合优于继承", "Protocol 接口", "继承层级", "composition", "继承太深", "继承链太长", "别用继承用组合", "子类越来越多", "deep inheritance", "组合代替继承", "mixin 滥用"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 优先组合与 Protocol 接口，深继承层级须有明确理由。

1. 复用行为优先组合：把能力拆成小对象注入，而不是为复用几行代码继承一个大基类。
2. 跨模块依赖用 `Protocol` 描述所需形状，调用方不绑死具体类，测试替身也自然。
3. 继承保留给真正的 is-a 且层级浅（两层左右）的场景；深层级改组合。

---

## 设计理由

1. 继承把父类所有细节都绑进来，改父类怕牵一发动全身；组合只依赖用到的那点能力。
2. Protocol 是结构化的，现有类不用改就能满足接口，老代码接入成本低。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `BasePricerUnsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#BasePricerUnsafe -->
```python
class BasePricerUnsafe:
    """Counterexample for PY-CLS-003: inherit just to reuse one method."""

    def price_cents(self, sku: str) -> int:
        return len(sku) * 100
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `total_with_pricer`）。

<!-- sync-code: examples/patterns/extended_rules.py#total_with_pricer -->
```python
def total_with_pricer(pricer: Pricer, skus: list[str]) -> int:
    """Depend on the Protocol shape, not a concrete class. Ref: PY-CLS-003."""
    return sum(pricer.price_cents(sku) for sku in skus)
```

---

## 适用边界与例外

1. 框架要求的继承（异常类、测试基类、ORM 模型）按框架走。
2. 模板方法模式等明确设计可继承，但层级与扩展点要文档化。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_cls_003_protocol_composition` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Typing Specification — Protocols](https://typing.python.org/en/latest/spec/protocol.html)（`typing-spec`，核验日期：`2026-12-27`）
