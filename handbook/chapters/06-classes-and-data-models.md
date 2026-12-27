# 第6章 类、数据模型与组合设计

> **本章关联正式规则**：
> - [PY-CLS-001 禁止以可变对象作普通类属性在实例间共享，数据类可变默认值必须使用 `default_factory`](../rules/PY-CLS-001.md)（【强制】）
> - [PY-CLS-002 按值语义、不可变性与解耦需求选择 `dataclass`、`NamedTuple`、`TypedDict` 或 `Protocol`](../rules/PY-CLS-002.md)（【参考】）
> - [PY-CLS-003 优先组合与 Protocol 接口，深继承层级须有明确理由](../rules/PY-CLS-003.md)（【推荐】）

## 1. 本章解决什么工程问题

Python 既支持面向对象，也支持函数式、模块级过程式与结构化协议编程。工程中最常见的两极失误是：

1. **混淆类属性与实例属性导致跨实例串改**：在普通类体中写 `tags: list[str] = []`，结果所有订单实例共享同一个列表对象。
2. **高估 `@dataclass(frozen=True)` 的不可变保证**：把 `frozen=True` 当作“深度不可变且天然线程安全”，却在字段里塞进 `list`/`dict`，结果内容仍可被原地篡改且对象不可哈希。
3. **机械移植 Java 风格类层次**：为简单的一两个业务函数套上 `AbstractBaseOrderHandler` → `DefaultOrderHandlerImpl` → `OrderHandlerFactory` 三四层继承与接口后缀，制造大量无意义的样板与紧耦合。
4. **继承滥用与不变量失守**：通过多层继承复写内部方法、在 `@property` 里偷偷执行网络或数据库 I/O、或者破坏 `__eq__` / `__hash__` 对称性。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 通用数据模型与面向对象设计。
- **关键版本特性**：
  - `@dataclass(frozen=True, slots=True)` 与 `kw_only=True` 在 Python `3.10+` 均已正式可用，兼容本仓库 `3.11` 基线；
  - `typing.Protocol`（PEP 544）与 `collections.abc` 抽象协议在 Python `3.11–3.15` 全线可用；
  - `@typing.override`（PEP 698）自 Python `3.12` 起内置于标准库 `typing`，需兼容 Python `3.11` 的通用源码不应直接从 `typing` 导入 `override`。

---

## 3. 核心工程决策

### 3.1 类属性与实例属性的严格边界

- **类属性仅用于类级只读常量、类型元信息或描述符**：例如 `UNITS_PER_BOX: ClassVar[int] = 2`。在 `dataclass` 中使用 `typing.ClassVar` 显式标记类级常量，既避免被误当成构造字段，也让 mypy 阻止实例级意外覆盖。
- **实例级可变状态必须在 `__init__`（或 `dataclass` 的 `default_factory`）中按实例创建**：
  - 普通类：在 `__init__` 中初始化 `self.tags: list[str] = []`；
  - `dataclass` 为每个实例创建独立列表时使用 `field(default_factory=list)`。从 3.11 起，数据类用不可哈希近似识别可变默认值。可哈希的可变对象仍可能通过。工厂若返回同一列表，或调用者显式传入同一列表，两个实例仍会共享状态。

### 3.2 数据模型选型：`dataclass`、`NamedTuple`、`TypedDict` 与普通类（关联 `PY-CLS-002`）

| 模型载体 | 核心特征 | 典型适用场景 | 不适用场景 |
| --- | --- | --- | --- |
| `@dataclass(frozen=True, slots=True)` | 具名不可变值对象、低内存、可校验不变量（`__post_init__`） | 领域值对象、导入记录（如 [`ReplenishmentRecord`](../../examples/replenishment/importer.py)）、配置快照 | 需要频繁原地变更且含大量可变容器的聚合 |
| `@dataclass(slots=True)` | 可变结构化领域对象、减少属性字典开销 | 明确需要演进状态的领域草稿或内存聚合（如 [`OrderDraft`](../../examples/patterns/core_patterns.py)） | 需要作字典键或跨线程无锁共享 |
| `NamedTuple` | 真实元组子类、天然支持解包与下标、极低内存 | 固定小型多返回值、坐标、轻量级不可变键 | 需要复杂继承或大量可选演进字段 |
| `TypedDict` | 静态描述 `dict` 键与值类型，运行时仍是普通 `dict` | 贴近外部 JSON/RPC 字典结构且不想包装对象的适配层 | 需要封装业务方法、不变量校验或强运行期类型检查 |
| 普通类（带 `__init__`） | 显式控制资源生命周期、依赖注入与行为封装 | 持有连接、锁、客户端会话或复杂状态机的服务对象 | 纯数据载体（手写 `__init__`/`__repr__`/`__eq__` 徒增样板） |

### 3.3 `frozen=True` 的真实能力与限制

`@dataclass(frozen=True)` 的真实机制是通过生成拦截 `__setattr__` 与 `__delattr__` 的方法，阻止对实例字段执行重新绑定（触发 `FrozenInstanceError`）。但它有三个容易被误解的边界：

1. **检查嵌套引用**。`frozen=True` 限制字段重新赋值，字段里的列表仍可追加。快照可以用 `tuple[str, ...]`。`MappingProxyType` 是动态只读视图，原字典变化对读者可见，嵌套可变值也没有冻结。
2. **仅冻结类接口而非绕过反射**：调用 `object.__setattr__(self, ...)` 仍可改写字段（常用于 `__post_init__` 内部归一化，但不应在外部滥用）。
3. **`slots=True` 的额外收益**：在 Python `3.11+` 中对值对象组合使用 `@dataclass(frozen=True, slots=True)`，既能显著降低大量实例的内存占用，也能拦截拼错属性名的静默动态赋值；但在需要多重继承或动态弱引用（除非显式 `weakref_slot=True`）时需评估限制。

### 3.4 属性（`@property`）、描述符与封装边界

- **Python 不需要无意义的 Java 式 getter/setter**：先直接暴露普通属性；未来需要校验或衍生计算时，再无破坏地演进为 `@property`——这是 Python 统一属性访问协议的核心优势。
- **`@property` 必须保持轻量、无意外副作用**：调用方读取 `order.total_units` 时预期它是 $O(1)$ 或轻量的纯内存计算。**禁止**在 `@property` 中隐藏数据库查询、HTTP 调用、文件写入或修改对象核心状态——这类重操作应写成明确动词方法（如 `load_items()`、`fetch_remote_status()`）。

### 3.5 `Protocol`、`ABC` 与鸭子类型的分工（关联 `PY-CLS-003`）

1. **优先 `typing.Protocol`（结构化子类型）解耦协作者**：当某个函数或服务只需要调用对象上的 `read()`、`send(payload)` 或 `calculate(boxes)` 方法时，定义一个聚焦的小 `Protocol`（如 `OrderRepository`）即可让任意实现该签名的类与测试替身自然满足契约，无需强迫所有实现类继承公共基类。
2. **何时使用 `abc.ABC`（名义子类型）**：当确实需要在基类中共享受控模板方法、公共不变量或需要在运行时通过 `isinstance()` 按显式继承层次分派插件家族时，使用 `ABC` + `@abstractmethod`。
3. **拒绝为单一实现硬造接口**：不要机械仿照 Java 为仓库里唯一一个 `ReplenishmentImporter` 先写 `IReplenishmentImporter` 接口再写 `ReplenishmentImporterImpl` 实现类。只有当存在多个真实实现或需要清晰的外部边界隔离（如测试替身、不同存储后端）时，才抽取 `Protocol` 或 `ABC`。

### 3.6 组合优先于继承与依赖注入（关联 `PY-CLS-003`）

- **组合优先于继承**：除非子类在语义上严格满足“是一个（is-a）”且完全遵守里氏替换原则（不收紧前置条件、不破坏父类不变量），否则应把复用逻辑抽成独立函数或作为构造参数组合进来。
- **显式构造注入，不依赖全局单例或魔法容器**：Python 的依赖注入最简洁的方式就是把协作者（如数据库连接工厂、时钟函数、HTTP 客户端）直接作为函数参数或类 `__init__` 参数传入，测试时直接传入轻量假实现或临时 SQLite 实例，无需沉重的反射 DI 框架。

### 3.7 相等性与哈希契约

- 值对象（`@dataclass(frozen=True)` 且全字段不可变）自动获得按字段值判等与一致的 `__hash__`。
- 类定义了 `__eq__` 却未声明 `__hash__` 时，Python 会把后者设为 `None`。核对相等性与哈希所用字段及其生命周期，避免用 `unsafe_hash=True` 掩盖键在使用期间变化的问题。
- 若使用 `dataclass` 且某些辅助字段（如缓存、诊断上下文）不应参与相等性比较或 `repr` 敏感输出，应显式标记 `field(compare=False, repr=False)`。

---

## 4. 实战案例：两笔订单错误共享同一份标签列表（关联 `PY-CLS-001` / `PY-CLS-002`）

两笔订单各打各的标签，结果标签串到了一起——问题不在打标签的代码，在类定义那一行。下面先看串污怎么发生的，再按值语义选载体：只读快照用 frozen `dataclass`，还要改的草稿用 `default_factory`（[PY-CLS-001](../rules/PY-CLS-001.md)、[PY-CLS-002](../rules/PY-CLS-002.md)；组合与 `Protocol` 解耦是 [PY-CLS-003](../rules/PY-CLS-003.md) 的事，见 §3.5、§3.6）。

### 4.1 违规反例：可变类属性导致跨实例状态串污

```python
# 教学反例：tags 定义在类体中，所有 Order 实例共享同一个 list 对象
class BrokenOrder:
    tags: list[str] = []

    def __init__(self, order_id: str) -> None:
        self.order_id = order_id


order_a = BrokenOrder("ORD-001")
order_b = BrokenOrder("ORD-002")
order_a.tags.append("urgent")

# 灾难结果：order_b.tags 也被静默污染为 ["urgent"]，且 order_a.tags is order_b.tags！
```

### 4.2 合规正例：按不可变快照与可变草稿场景分别建模

```python
# 教学正例：只读领域结果使用 frozen + slots + 不可变元组；可变聚合使用 default_factory
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class FinalizedOrder:
    """已确认订单快照：真正不可变，安全用于缓存键、跨函数传递与哈希集合。"""

    order_id: str
    tags: tuple[str, ...] = ()


@dataclass(slots=True)
class MutableOrderDraft:
    """编辑中订单草稿：通过 default_factory 为每个实例创建独立列表。"""

    order_id: str
    tags: list[str] = field(default_factory=list)
```

- 如果只读取标签，选用 `FinalizedOrder`（`tuple[str, ...]`），连嵌套原地修改的风险都一并消除；
- 如果确实需要按步骤增删标签，选用 `MutableOrderDraft` 并使用 `field(default_factory=list)`，并在需要派发独立副本时遵循 [PY-OBJ-001](../rules/PY-OBJ-001.md) 隔离嵌套可变列表。

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| `dataclass` 字段写死 `= []` / `= {}` | Python 运行时装饰器直接抛 `ValueError` | 普通非 `dataclass` 类的可变类属性（如上例 `BrokenOrder`）、自定义可变对象默认实例 |
| `frozen=True` 字段重绑定、`Protocol` 结构兼容 | mypy `strict = true` 静态拦截 | `frozen` 对象内部可变容器被原地 `append` / `update`、`@property` 隐藏重 I/O |
| 过度继承、伪 Java 分层、不合理 `unsafe_hash=True` | 静态工具无法判定设计合理性 | 必须由架构与代码评审把关 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-CLS-001](../rules/PY-CLS-001.md) · [PY-CLS-002](../rules/PY-CLS-002.md) · [PY-CLS-003](../rules/PY-CLS-003.md)
- **关联规则**：[PY-OBJ-001 复制含嵌套可变状态的业务对象时必须明确保证隔离边界](../rules/PY-OBJ-001.md)
- [第3章 对象模型、数据类型与引用语义](./03-object-model-and-references.md)：哈希契约与浅深拷贝底层机制。
- [第7章 类型注解与公共接口](./07-type-annotations-and-interfaces.md)：`Protocol`、`TypedDict` 与公共类型契约。
- [第17章 项目结构与模块边界](./17-project-structure-and-boundaries.md)：拒绝过度分层与业务核心隔离。

---

## 7. 权威来源

- [mutable-default-values](https://docs.python.org/3.11/library/dataclasses.html#mutable-default-values) · [types.MappingProxyType](https://docs.python.org/3.11/library/types.html#types.MappingProxyType)（官方文档，2026-12-18 核验）

- [Python 3.15 Standard Library — dataclasses](https://docs.python.org/3.15/library/dataclasses.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python Typing Specification — Protocols](https://typing.python.org/en/latest/spec/protocol.html)（`typing-spec`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — abc (Abstract Base Classes)](https://docs.python.org/3.15/library/abc.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 普通类定义体中是否误把可变容器写成类属性，导致所有实例共享同一份状态？
2. 标记为 `@dataclass(frozen=True)` 的值对象，其字段是否真正使用了不可变类型（如 `tuple`、`frozenset`），而非内嵌可原地修改的 `list`/`dict`？
3. `@property` 实现是否隐藏了网络请求、磁盘/数据库 I/O 或意外状态变更？
4. 是否出现了“只有单一实现却照搬 Java 风格强造抽象接口和 `Impl` 后缀”的冗余层次？
5. 是否存在为了放进集合而给可变类强加 `unsafe_hash=True` 或基于可变字段的 `__hash__`？

---

## 补充：常用写法与取舍

为了复用两个重试方法，继承了一个带连接池、配置加载和一堆钩子的 `BaseService`。从此父类改个初始化顺序，子类就跟着抖；想单独测这个类，还得先把父类那一整套依赖喂饱。这是 §3.6 说的组合优先在实际项目里的样子，账单也要认：转发方法写多了，又开始想念继承的省事，转发层薄到只剩透传时，就该想想是不是拆错了边界。

还有两个容易忘的点。Protocol 是静态契约，运行时不校验，传错对象要等调用到缺失方法时才报错，边界上的输入该验还得验（第 8 章）。继承也不是禁用——异常类必须继承 `Exception`，框架的扩展点（测试基类、视图基类）本来就要求子类化，这时候硬用组合反而绕。

相关正式规则：[PY-CLS-003](../rules/PY-CLS-003.md)。
