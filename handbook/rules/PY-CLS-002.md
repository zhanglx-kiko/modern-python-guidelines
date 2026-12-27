# PY-CLS-002 按值语义、不可变性与解耦需求选择 `dataclass`、`NamedTuple`、`TypedDict` 或 `Protocol`

## 规则元数据

```toml
id = "PY-CLS-002"
title_zh = "按值语义、不可变性与解耦需求选择 `dataclass`、`NamedTuple`、`TypedDict` 或 `Protocol`"
title_en = "Choose `dataclass`, `NamedTuple`, `TypedDict`, or `Protocol` by Data Role and Decoupling Needs"
level = "reference"
level_zh = "参考"
chapter_number = 6
chapter_zh = "第6章 类、数据模型与组合设计"
chapter_en = "Chapter 6 · Classes, Data Models, and Composition"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下领域数据模型、JSON 边界适配器与协作者接口抽象的架构选型。"
applicability_en = "Applies across Python 3.11–3.15 when selecting Pythonic data carriers and collaborator abstractions."
summary_en = "Select `dataclass(frozen=True, slots=True)` for domain value objects, `NamedTuple` for lightweight unpackable tuples, `TypedDict` for JSON-shaped dicts, and `Protocol` for structural collaborator decoupling instead of mechanical Java-style inheritance hierarchies."
verified_date = "2026-12-16"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "数据模型与抽象层次选型属于架构权衡，静态检查器仅能验证所选结构的类型一致性，无法判定抽象是否过度或载体是否贴合业务演进。",
]
not_covered_en = [
  "Selecting between dataclasses, NamedTuples, TypedDicts, and Protocols is a design trade-off that static tools cannot adjudicate beyond type consistency.",
]

[[examples.compliant]]
path = "examples/patterns/api_and_modules.py"
symbol = "summarize_order_value"
description_zh = "结合 `Protocol` 解耦价格查询、`NamedTuple` 表达轻量不可变报价、`TypedDict` 描述边界字典输出。"
description_en = "Combines `Protocol` for structural decoupling, `NamedTuple` for immutable quotes, and `TypedDict` for dict-shaped boundary output."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "summarize_order_with_untyped_tuples"
description_zh = "对照方案：以位置下标访问无具名原始三元组并返回宽泛字典，字段增长后可读性与演进安全性明显下降（属合法 Python 语法但非复杂业务首选）。"
description_en = "Contrast approach using raw positional tuples (`item[1] * item[2]`) and an untyped dict, which stays valid Python yet becomes brittle as fields evolve."

[[tests]]
path = "tests/test_stage3_foundations.py"
symbol = "test_py_cls_002_protocol_typeddict_namedtuple_role_selection"
description_zh = "验证结构化 `Protocol` 与轻量值载体无须强制基类继承即可完成业务汇总与测试替身注入。"

[[sources]]
title = "Python Typing Specification — Protocols & TypedDict"
url = "https://typing.python.org/en/latest/spec/protocol.html"
kind = "typing-spec"
verified_date = "2026-12-16"
note_zh = "官方 Typing Specification 定义结构化子类型 `Protocol` 契约。"

[[sources]]
title = "Python 3.15 Standard Library — dataclasses & typing.NamedTuple"
url = "https://docs.python.org/3.15/library/dataclasses.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "标准库提供轻量数据类与具名元组机制，避免手写样板。"

[[sources]]
title = "Lingxiao Edition Engineering Decision — Pythonic Data Modeling Trade-offs"
ref = "handbook/chapters/06-classes-and-data-models.md"
kind = "lingxiao-decision"
verified_date = "2026-12-16"
note_zh = "凌霄版参考指南：按实际职责选用 Python 原生数据模型，拒绝机械照搬 Java 多层接口与实现后缀。"
[agent]
priority = 3
trigger_terms = ["PY-CLS-002", "按值语义、不可变性与解耦需求选择 `dataclass`、`NamedTuple`、`TypedDict` 或 `Protocol`", "第6章 类、数据模型与组合设计", "dataclass", "NamedTuple", "TypedDict", "Protocol 类型", "值语义", "不可变对象", "数据类怎么选", "具名元组", "类型字典", "frozen=True", "不可变数据类", "value object", "选哪种数据模型"]
preflight_zh = ["明确对象是值、记录、可变实体还是行为协议。", "核对运行时实例化、序列化和调用方类型需求。"]
required_evidence_zh = ["验证构造、比较、变更和序列化行为，并运行静态类型检查。", "用调用方对照证明 Protocol 或结构类型的边界实际生效。"]
stop_conditions_zh = ["类型语义、可变性或运行时构造方式不清时停止抽象替换。", "只凭类型声明而未核对运行时行为时不得宣称兼容。"]
human_decision_zh = ["需要改变公共类型、序列化格式或实例化方式时由负责人裁决。"]
```

---

## 规则正文

**【参考】** 在设计 Python 数据载体与协作者边界时，应按实际语义与演进需求选择合适的原生工具，而非用原始位置元组/裸 `dict` 承载核心模型，也不必为单一实现机械堆叠抽象基类与 `Impl` 层次：

1. **核心领域值对象**：优先 `@dataclass(frozen=True, slots=True)`（配合不可变字段类型）；
2. **小型定长、需位置解包或元组兼容的不可变记录**：可选 `typing.NamedTuple`；
3. **贴近外部 JSON/字典协议的边界数据结构**：可选 `typing.TypedDict`（运行期仍是普通 `dict`）；
4. **多实现或测试替身解耦**：优先轻量 `typing.Protocol`（结构化子类型），确需共享模板方法或运行期名义继承层次时再选 `abc.ABC`。

---

## 设计理由

1. **降低演进脆弱性与样板负担**：原始三元组 `(sku, qty, price)` 通过 `item[1] * item[2]` 运算虽然是完全合法的 Python 代码，但一旦调换或新增字段就容易引发静默算错；具名载体与 `TypedDict` 能同时提供静态类型校验与自解释字段名。
2. **发挥 Python 结构化子类型优势**：`Protocol` 让内存测试桩与真实数据库仓储无须共同继承庞大基类树即可满足同一类型契约。
3. **为何定为【参考】**：数据模型选择高度依赖领域复杂度、性能特征与既有代码风格，只要边界清晰、类型安全，多种合法方案皆可成立，因此作为决策参考而非门禁红线。

---

## 违规反例

对照方案（说明条件取舍，非 Python 语言错误）：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `summarize_order_with_untyped_tuples`）。短小内部脚本使用原始元组尚可接受，但在跨模块核心业务中以魔法下标 `item[1]`、`item[2]` 表达数量和单价会显著放大维护成本。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#summarize_order_with_untyped_tuples -->
```python
def summarize_order_with_untyped_tuples(
    rows: Iterable[tuple[str, int, int]],
) -> dict[str, object]:
    """Contrast example for PY-CLS-002: positional raw tuples obscure field semantics."""
    total = 0
    for item in rows:
        total += item[1] * item[2]
    return {"total": total}
```

---

## 合规正例

推荐方案：[`examples/patterns/api_and_modules.py`](../../examples/patterns/api_and_modules.py)（函数 `summarize_order_value`，配合同文件 `PriceLookup`、`SkuPriceQuote`、`OrderSummaryDict`）。

<!-- sync-code: examples/patterns/api_and_modules.py#summarize_order_value -->
```python
def summarize_order_value(
    order_id: str,
    quantities: Mapping[str, int],
    lookup: PriceLookup,
) -> OrderSummaryDict:
    """Compute an order summary using Protocol decoupling and TypedDict boundary shape.

    Ref: PY-CLS-002. Demonstrates choosing lightweight ``Protocol`` + ``TypedDict``
    + ``NamedTuple`` / ``dataclass`` by role rather than creating Java-style
    inheritance hierarchies.
    """
    total_cents = 0
    for sku, qty in quantities.items():
        if qty < 0:
            raise ValueError(f"negative quantity for {sku!r}")
        quote = SkuPriceQuote(
            sku=sku, unit_price_cents=lookup.get_unit_price_cents(sku)
        )
        total_cents += quote.unit_price_cents * qty
    return {"order_id": order_id, "total_cents": total_cents}
```

---

## 适用边界与例外

1. **极短局部作用域内的二元组**：如 `for idx, line in enumerate(lines):` 或局部 `(key, value)` 解包，直接使用普通元组最简洁自然。
2. **仅存在单一实现且无测试隔离需求**：不必为了“面向接口编程”硬造 `Protocol` 或 `ABC`。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。mypy 可验证选定后的 `Protocol`/`TypedDict`/`dataclass` 结构一致性，但架构选型本身依赖评审判断。

---

## 对应自动化测试

- [`tests/test_stage3_foundations.py`](../../tests/test_stage3_foundations.py)（`test_py_cls_002_protocol_typeddict_namedtuple_role_selection`）：验证结构化 `Protocol` 实现与结果汇总行为。

---

## 权威来源

- [Python Typing Specification — Protocols](https://typing.python.org/en/latest/spec/protocol.html)（`typing-spec`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — dataclasses](https://docs.python.org/3.15/library/dataclasses.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- 凌霄版数据模型选型参考：[`handbook/chapters/06-classes-and-data-models.md`](../chapters/06-classes-and-data-models.md)（`lingxiao-decision`，核验日期：`2026-12-16`）
