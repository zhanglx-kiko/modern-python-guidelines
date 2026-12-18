# PY-CLS-001 禁止以可变对象作普通类属性在实例间共享，数据类可变默认值必须使用 `default_factory`

## 规则元数据

```toml
id = "PY-CLS-001"
title_zh = "禁止以可变对象作普通类属性在实例间共享，数据类可变默认值必须使用 `default_factory`"
title_en = "Never Share Mutable Objects as Class Attributes; Use `default_factory` for Mutable Dataclass Fields"
level = "mandatory"
level_zh = "强制"
chapter_number = 6
chapter_zh = "第6章 类、数据模型与组合设计"
chapter_en = "Chapter 6 · Classes, Data Models, and Composition"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有普通类及 `dataclass` 领域模型中的实例级状态初始化。"
applicability_en = "Applies across Python 3.11–3.15 to instance-level mutable state in ordinary classes and dataclasses."
summary_en = "Initialize per-instance mutable containers inside `__init__` or via `dataclasses.field(default_factory=...)`, or use immutable tuples in frozen value objects; never place per-instance mutable lists/dicts on the class body."
verified_date = "2026-12-16"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "Python `dataclasses` 运行期仅会拒绝直接把内置不可哈希容器（如 `[]`/`{}`）写成字段默认值，不会阻止普通类体中写 `tags: list[str] = []`。",
  "Ruff 基线规则与 mypy `strict = true` 均允许普通类上的 `tags: list[str] = []` 合法通过，必须依靠测试与评审防范跨实例污染。",
]
not_covered_en = [
  "Python's `@dataclass` decorator rejects bare built-in mutable defaults at class creation time, but ordinary classes allow `tags: list[str] = []` silently.",
  "Both baseline Ruff and strict mypy accept mutable class attributes on ordinary classes; behavioral isolation tests and code review are required.",
]

[[examples.compliant]]
path = "examples/patterns/api_and_modules.py"
symbol = "MutableOrderDraft"
description_zh = "可变数据类使用 `field(default_factory=list)` 为每个实例创建独立列表。"
description_en = "Mutable dataclass isolates per-instance lists via `field(default_factory=list)`."

[[examples.compliant]]
path = "examples/patterns/api_and_modules.py"
symbol = "FinalizedOrder"
description_zh = "只读快照数据类采用 `frozen=True, slots=True` 与不可变 `tuple[str, ...]`，杜绝嵌套可变共享。"
description_en = "Immutable snapshot dataclass uses `frozen=True, slots=True` and `tuple[str, ...]`."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "SharedTagsBrokenOrder"
description_zh = "在普通类体中声明 `tags: list[str] = []`，导致不同订单实例共享并互相篡改同一标签列表。"
description_en = "Defines `tags: list[str] = []` on the class body so separate order instances share and corrupt one list."

[[tests]]
path = "tests/test_stage3_foundations.py"
symbol = "test_py_cls_001_isolated_default_factory_and_frozen_tuple_vs_shared_class_attr"
description_zh = "对比验证普通类可变类属性污染兄弟实例，以及 `default_factory` 与不可变快照的隔离效果。"

[[sources]]
title = "Python 3.15 Tutorial — Class and Instance Variables"
url = "https://docs.python.org/3.15/tutorial/classes.html#class-and-instance-variables"
kind = "python-language-reference"
verified_date = "2026-12-16"
note_zh = "官方明确指出将可变列表定义为类变量会导致所有实例共享同一个列表对象。"

[[sources]]
title = "Python 3.15 Standard Library — dataclasses (`default_factory` & Mutable Default Values)"
url = "https://docs.python.org/3.15/library/dataclasses.html#mutable-default-values"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "说明 `dataclass` 必须通过 `field(default_factory=...)` 构造可变字段默认值，并明确 `frozen=True` 仅保护顶层重绑定。"
```

---

## 规则正文

**【强制】** 表示单个实例独立拥有的可变状态（如列表、字典、集合或可变子对象），**严禁**定义为普通类的类属性；在普通类中必须在 `__init__` 内为 `self` 独立初始化，在 `dataclass` 中必须使用 `field(default_factory=...)`；对于只读不可变值对象，应优先使用 `@dataclass(frozen=True, slots=True)` 配合 `tuple`、`frozenset` 等不可变成员类型。

---

## 设计理由

1. **普通类体赋值只在类定义时求值一次**：在 `class BrokenOrder:` 中写 `tags: list[str] = []` 后，只要实例未重新绑定 `self.tags = ...`，调用 `order_a.tags.append("urgent")` 就会直接修改类对象上那唯一一份 `list`，令 `order_b.tags` 同步被污染。
2. **`dataclass` 与普通类的防线差异**：`@dataclass` 会对 `list`/`dict`/`set` 等不可哈希默认值抛出 `ValueError`，但普通类及自定义可变对象没有这层运行期拦截，且静态类型检查器也会将 `tags: list[str] = []` 视为合法类/实例属性声明。
3. **只读模型彻底消除共享风险**：当领域对象无需原地增删元素时，采用 `tuple[str, ...]` + `frozen=True` 不仅避免状态污染，还能自然支持可哈希与安全共享。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（类 `SharedTagsBrokenOrder`）。该类通过 Ruff 与严格 mypy 零告警，但所有实例的 `tags` 指向同一列表。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#SharedTagsBrokenOrder -->
```python
class SharedTagsBrokenOrder:
    """Counterexample for PY-CLS-001: mutable class attribute shared by all instances."""

    tags: list[str] = []

    def __init__(self, order_id: str) -> None:
        self.order_id = order_id
```

---

## 合规正例

源码位置：[`examples/patterns/api_and_modules.py`](../../examples/patterns/api_and_modules.py)（`MutableOrderDraft` 与 `FinalizedOrder`）。按可变草稿与不可变快照分别建模：

<!-- sync-code: examples/patterns/api_and_modules.py#MutableOrderDraft -->
```python
@dataclass(slots=True)
class MutableOrderDraft:
    """Editable order draft isolating mutable tag lists per instance via default_factory.

    Ref: PY-CLS-001. Never defines a mutable list as a shared class attribute.
    """

    order_id: str
    tags: list[str] = field(default_factory=list)
```

<!-- sync-code: examples/patterns/api_and_modules.py#FinalizedOrder -->
```python
@dataclass(frozen=True, slots=True)
class FinalizedOrder:
    """Immutable finalized order snapshot safe for sharing and hashing.

    Ref: PY-CLS-001. Uses an immutable ``tuple[str, ...]`` so neither top-level
    attributes nor nested tag elements can be mutated after creation.
    """

    order_id: str
    tags: tuple[str, ...] = ()
```

---

## 适用边界与例外

1. **确属全类共享的只读常量或受控注册表**：应显式标注 `ClassVar[...]`（在 `dataclass` 中同时避免成为构造字段），优先使用不可变容器（`tuple`、`frozenset`、`MappingProxyType`）；若确为受控类级缓存/注册表，必须写明并发锁与清理边界。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。
- **覆盖边界**：Ruff 可选 `RUF012`（当前未在根仓启用）仅对部分类可变属性给出提示；跨实例隔离必须依赖行为测试与评审。

---

## 对应自动化测试

- [`tests/test_stage3_foundations.py`](../../tests/test_stage3_foundations.py)（`test_py_cls_001_isolated_default_factory_and_frozen_tuple_vs_shared_class_attr`）：验证普通类属性污染兄弟实例与 `default_factory`/不可变快照的隔离效果。

---

## 权威来源

- [Python 3.15 Tutorial — Class and Instance Variables](https://docs.python.org/3.15/tutorial/classes.html#class-and-instance-variables)（`python-language-reference`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — dataclasses Mutable Default Values](https://docs.python.org/3.15/library/dataclasses.html#mutable-default-values)（`python-stdlib-docs`，核验日期：`2026-12-16`）
