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
applicability_zh = "为复用行为想继承、或跨模块依赖想绑具体类的时候；框架要求的继承（异常、ORM 模型）按框架走。"
applicability_en = "When reaching for inheritance to reuse behavior or binding cross-module dependencies to concrete classes; framework-mandated inheritance follows the framework."
summary_en = "Compose behavior from small objects; depend on Protocol shapes instead of concrete base classes."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具数得出继承层数，但这是真 is-a 还是只想借个方法，要看领域语义。",
]
not_covered_en = [
  "Tools can count inheritance depth, but whether it is a true is-a or borrowing one method is a domain judgment.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "total_with_pricer"
description_zh = "total_with_pricer 只依赖 Pricer 这个 Protocol 形状，任何带 price_cents 的对象都能注入，替身也自然。"
description_en = "total_with_pricer depends only on the Pricer Protocol shape; anything with price_cents injects cleanly, fakes included."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "DiscountedPricer"
description_zh = "DiscountedPricer 组合包装任意 Pricer 实现折扣，不继承任何基类。"
description_en = "DiscountedPricer wraps any Pricer by composition to apply a discount, inheriting nothing."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "DeepPricerHierarchyUnsafe"
description_zh = "DeepPricerHierarchyUnsafe 三层继承只为复用定价，子类还被迫背上导出 PDF、审计日志这些无关方法。"
description_en = "DeepPricerHierarchyUnsafe stacks three inheritance layers to reuse pricing, forcing unrelated export/audit methods on the subclass."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_cls_003_protocol_composition"
description_zh = "注入手写替身或组合包装的 DiscountedPricer 都能算总价，证明调用方没绑死具体类；反例三层继承被迫实现无关方法。"

[[sources]]
title = "Python Typing Specification — Protocols"
url = "https://typing.python.org/en/latest/spec/protocol.html"
kind = "typing-spec"
verified_date = "2026-12-27"
note_zh = "typing 规范的 Protocol 一节：结构化接口让现有类不用改就能满足形状，是本条组合优先的底座。"
[agent]
priority = 2
trigger_terms = ["第6章 类、数据模型与组合设计", "PY-CLS-003", "优先组合与 Protocol 接口，深继承层级须有明确理由", "组合优于继承", "Protocol 接口", "继承层级", "composition", "继承太深", "继承链太长", "别用继承用组合", "子类越来越多", "deep inheritance", "组合代替继承", "mixin 滥用"]
preflight_zh = ["先问这是不是真 is-a：只是想借几行行为就组合注入，层级超过两层左右先警觉。", "跨模块依赖先列清实际用到的能力面，Protocol 只写用到的那几个方法。"]
required_evidence_zh = ["调用方依赖的是 Protocol 或注入的小对象，测试替身不用继承生产类就能顶上。", "保留下来的继承能说清 is-a 理由和扩展点，层级浅且文档化。"]
stop_conditions_zh = ["框架或存量设计强绑深继承、拆组合要动一大片调用方时停下，先列迁移步骤请人定节奏。"]
human_decision_zh = ["接口形状由哪方定义、模板方法这类继承设计保留与否，由负责人定。"]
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

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（类 `DeepPricerHierarchyUnsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#DeepPricerHierarchyUnsafe -->
```python
class DeepPricerHierarchyUnsafe:
    """Counterexample for PY-CLS-003: three layers to reuse one method.

    The VIP pricer only wants pricing, but inheriting the chain drags in
    report export and audit hooks it must stub out or inherit broken.
    """

    class ReportExporter:
        def export_pdf(self) -> bytes:
            raise NotImplementedError

    class BasePricer(ReportExporter):
        def price_cents(self, sku: str) -> int:
            return len(sku) * 100

        def audit_log(self) -> str:
            raise NotImplementedError

    class VipPricer(BasePricer):
        def price_cents(self, sku: str) -> int:
            return len(sku) * 90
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

组合注入的写法，折扣靠包装而不是继承：

<!-- sync-code: examples/patterns/extended_rules.py#DiscountedPricer -->
```python
class DiscountedPricer:
    """Composition: wrap any Pricer instead of subclassing one. Ref: PY-CLS-003."""

    def __init__(self, inner: Pricer, *, percent_off: int) -> None:
        self._inner = inner
        self._percent_off = percent_off

    def price_cents(self, sku: str) -> int:
        return self._inner.price_cents(sku) * (100 - self._percent_off) // 100
```

---

## 适用边界与例外

1. 框架要求的继承（异常类、测试基类、ORM 模型）按框架走。
2. 模板方法模式等明确设计可继承，但层级与扩展点要文档化。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具数得出继承层数，但这是真 is-a 还是只想借个方法，要看领域语义。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_cls_003_protocol_composition`：注入手写替身或组合包装的 DiscountedPricer 都能算总价，证明调用方没绑死具体类；反例三层继承被迫实现无关方法。

---

## 权威来源

- [Python Typing Specification — Protocols](https://typing.python.org/en/latest/spec/protocol.html)（`typing-spec`，核验日期：`2026-12-27`）
