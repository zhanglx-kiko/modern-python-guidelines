# 第3章 对象模型、数据类型与引用语义

> **本章关联正式规则**：
> - [PY-OBJ-001 复制含嵌套可变状态的业务对象时必须明确保证隔离边界](../rules/PY-OBJ-001.md)（【强制】）
> - [PY-OBJ-002 判空必须使用 `is None` / `is not None` 且避免以真值测试混淆 `None`、`0` 与空容器](../rules/PY-OBJ-002.md)（【强制】，Ruff `E711` 局部覆盖）
> - [PY-OBJ-003 定义相等语义时 eq 与 hash 必须一致，可变对象慎入集合](../rules/PY-OBJ-003.md)（【推荐】）

## 1. 本章解决什么工程问题

Python 中“一切皆对象”，变量名本质上是**指向对象的引用标签**，而非 C/Java 语境下固定内存槽里的“值容器”。对引用语义理解不准确，会引发四类极难排查的数据污染缺陷：

1. **浅拷贝误以为深隔离**：复制了订单、配置或草稿字典/对象，修改副本中的嵌套列表或子对象时，把原始快照或缓存源数据一并篡改。
2. **混淆对象身份 `is` 与值相等 `==`**：用 `is` 比较字符串或整数，在小整数缓存或字符串驻留范围内碰巧通过测试，上线遇到大数或动态拼接字符串后突然失败。
3. **误用可变对象作字典键或破坏哈希不变量**：自定义可变类覆写 `__eq__` 后随意提供基于可变字段的 `__hash__`，对象放入 `dict`/`set` 后再修改字段，导致该对象在哈希表中无法再按原键定位。
4. **混淆 `None`、空容器与数值零的真值语义**：用 `if not value:` 同时拦截 `None`、`0`、`""`、`[]`，把合法业务边界值静默覆盖为默认值。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 全版本通用语言语义（对象身份、引用绑定、浅深拷贝、哈希契约与 `bool`/`None` 语义跨版本保持一致）。
- **核心区分**：
  - 对象三要素（身份 `id`、类型 `type`、值）与赋值仅绑定引用属于 **Python 语言保证**；
  - 小整数（如 `-5..256`）缓存或某些字面量字符串驻留属于 **CPython 实现细节**，不能作为业务逻辑依赖。

---

## 3. 核心工程决策

### 3.1 对象身份（`is`）与值相等（`==`）

1. **`is` / `is not` 仅用于身份判断**：只用于比较单例对象（`None`、`True`/`False` 的精确身份在需要区分 `1` 时，或模块级私有哨兵 `_UNSET = object()`），以及测试中显式断言两个变量是否指向同一对象或已经完成隔离（`cloned is not original`）。
2. **值比较使用 `==` / `!=`**：比较整数、字符串、字节串、列表、元组、自定义领域值对象时使用 `==`。在 CPython 中 `x = 256; y = 256; x is y` 可能为 `True`，而跨表达式计算出的 `1000` 往往返回 `False`——依赖这种行为属于严重隐患。
3. **特别注意 `bool` 与 `int` 的相等关系**：在 Python 中 `True == 1`、`False == 0`、`hash(True) == hash(1)` 且 `isinstance(True, int)` 为 `True`。在字典中 `{1: "a", True: "b"}` 只会保留一个键 `1` 且值被覆盖为 `"b"`！因此在涉及外部输入校验（见 [PY-VAL-001](../rules/PY-VAL-001.md)）或混合键空间时必须显式区分 `bool` 与 `int`。

### 3.2 名称绑定、可变对象与不可变对象

- **赋值不复制对象**：`b = a` 只是让名称 `b` 指向 `a` 当前引用的同一个对象。如果对象是不可变的（`int`、`str`、`bytes`、`tuple` 仅含不可变元素、`frozenset`），重新绑定 `b += 1` 不会影响 `a`；如果对象是可变的（`list`、`dict`、`set`、普通可变 `dataclass`），对 `b` 的原地修改（`append`、`pop`、`sort`、`update`、`+=`）会直接反映在 `a` 上。
- **区分四个容易混淆的概念**：
  1. **不可变容器**：例如 `tuple` 仅禁止增删或重绑定顶层槽位；如果写成 `tuple[OrderLine, ...]` 且其中的 `OrderLine` 本身是可变类（如含 `boxes: int` 与 `tags: list[str]`），调用方依然可以通过 `snapshot.lines[0].tags.append("x")` 改写内部状态！
  2. **不可变对象图（深度不可变值对象）**：当需要跨函数或跨线程安全传递只读快照时，每一层都应采用不可变类型，例如本仓库 [`examples/patterns/core_patterns.py`](../../examples/patterns/core_patterns.py) 中的 `FrozenOrderSnapshot` 持有 `tuple[FrozenOrderLine, ...]`，而每条 `FrozenOrderLine` 内部持有不可变的 `tags: tuple[str, ...]`。
  3. **只读视图（`types.MappingProxyType`）**：对已有字典提供只读包装，禁止通过该视图执行 `proxy[k] = v`（触发 `TypeError`）；但若底层源字典仍被持有并修改，视图会同步反映底层变化，且视图里的嵌套 `list` 仍可变——因此只读视图适用于“有意共享同一份只读参考表”，而不是快照隔离。
  4. **用对象作键**。哈希值要稳定，相等对象必须同哈希。默认按身份判等的实例可以有可变属性。按值判等时应稳定保存参与比较和哈希的字段。冻结数据类若把列表纳入自动生成的哈希，调用 `hash()` 仍会失败。

### 3.3 浅拷贝、深拷贝与嵌套可变对象隔离（关联 `PY-OBJ-001`）

当业务需要基于现有对象派生一份可独立演进的副本（例如复制补货草稿做改单试算、复制默认配置做租户覆写）时，必须明确对象图里哪些层是可变的：

- **浅拷贝的局限**：`list.copy()`、`dict.copy()`、`copy.copy(obj)`、`dataclasses.replace(obj)` 只复制最外层容器或字段引用，**内层列表、字典和可变子对象仍与原对象共享引用**。
- **何时使用显式领域克隆 vs `copy.deepcopy`**：
  - **优先显式结构化克隆**：对于结构清晰、层级有限的领域对象（如 `OrderDraft` 包含 `lines: list[OrderLine]`），显式重建嵌套可变部分（或将其重构为不可变元组 + 不可变子记录）速度更快、类型清晰，且不会意外深拷贝到挂在对象上的锁、文件句柄或数据库连接。
  - **何时使用 `copy.deepcopy`**：当处理结构动态的纯数据嵌套树（例如来自 JSON 的多层嵌套 `dict`/`list` 配置模板）且确认不含非数据资源句柄时，`copy.deepcopy` 是稳妥选择；但切勿将其绝对化为“所有复制一律调用 `deepcopy`”。
- **正式规范**：详细条款、例外与测试见正式规则 **[PY-OBJ-001](../rules/PY-OBJ-001.md)**。

### 3.4 可哈希性与字典键契约

Python 数据模型要求：若 `a == b`，则必须满足 `hash(a) == hash(b)`，且对象在作为 `dict` 键或 `set` 成员期间，其哈希值与相等性不得发生变化。

1. **可变容器默认不可哈希**：`list`、`dict`、`set` 的 `__hash__` 为 `None`，正是为了在源头阻止“入表后变异导致查不到键”的错误。
2. **自定义领域值对象需要作键时**：优先使用 `@dataclass(frozen=True, slots=True)` 且保证所有字段本身不可变（如 `str`、`int`、`tuple`、`Decimal`），由 Python 自动生成一致的 `__eq__` 与 `__hash__`。
3. **禁止为可变业务实体强行实现依赖可变字段的 `__hash__`**：如果实体的属性在生命周期内会变，但需要按主键身份判等或放进集合，要么只用不可变主键作为字典键（如 `orders_by_id: dict[str, Order]`），要么谨慎评估按身份哈希的语义并保持 `__eq__` 与 `__hash__` 严格一致。

### 3.5 `None`、真值测试与业务语义区分

Python 允许任何对象参与布尔真值测试（`bool(obj)`），空容器、`0`、`0.0`、`""` 与 `None` 均为假值。这在判断“集合是否非空”时很简洁（`if errors:`），但在区分“未提供”与“显式提供了空值或零值”时极易出错：

- 约定 `None` 表示未提供时使用 `is None`。若显式传入 `None` 表示清空，省略表示保留旧值，应另设哨兵或检查键是否存在。见 [PY-FUN-001](../rules/PY-FUN-001.md)。
- 当 `None` 本身也是合法值时（例如配置中显式把某项设为 `None` 表示关闭），应定义模块级唯一哨兵 `_UNSET: Final[object] = object()` 并使用 `if value is _UNSET:` 判断是否未传参；
- 校验数值上限、数量或金额时，用显式比较（如 `boxes >= 1`）而非 `if boxes:`，防止把 `0`、`-1`、`None` 混为一谈。

---

## 4. 实战案例：复制补货草稿引发的原订单串改与 `None` 身份判断

### 4.1 案例一：嵌套可变状态隔离与深度不可变快照（`PY-OBJ-001`）

对应 [PY-OBJ-001](../rules/PY-OBJ-001.md)，正反例对照如下：

- **反例源码**：[`fixtures/counterexamples/stage2_rule_gaps.py`](../../fixtures/counterexamples/stage2_rule_gaps.py) 中的 `clone_order_draft_shallow` 仅对 `OrderDraft` 执行 `copy.copy()`（浅拷贝）。当业务方基于原始补货草稿复制出一份试算草稿，并将其中一条明细的箱数从 `3` 改为 `9` 或追加新 SKU 时，**原始草稿的明细箱数和条目列表被同步篡改**，最终导致原单和试算单账实不符。
- **正例源码**：[`examples/patterns/core_patterns.py`](../../examples/patterns/core_patterns.py) 提供两种合规建模——（1）需要继续编辑草稿时，`clone_order_draft_isolated` 显式构造新的 `lines` 列表与独立的 `OrderLine` 副本（含隔离 `tags` 列表）；（2）仅用于只读传递、缓存键或集合成员时，使用 `FrozenOrderSnapshot`（`tuple[FrozenOrderLine, ...]` + `tags: tuple[str, ...]`）实现真正不可变对象图。
- **自动化验证**： [`tests/test_rule_py_obj_001.py`](../../tests/test_rule_py_obj_001.py)（浅拷贝污染、隔离复制、冻结快照、`MappingProxyType` 只读共享）

### 4.2 案例二：自定义 `__eq__` 破坏 `== None` 判断（`PY-OBJ-002`）

对应 [PY-OBJ-002](../rules/PY-OBJ-002.md)，正反例对照如下：

SKU 反例使用 `== None`，Ruff 报 `E711`。测试传入重载 `__eq__` 的字符串子类，观察到非空 SKU 也被误判为缺失。正例用 `is None` 判断可选上限，另一个测试验证显式的 `0` 不会被默认值覆盖。

> **实测依据** [PY-OBJ-002](../rules/PY-OBJ-002.md) · [`resolve_optional_limit`](../../examples/patterns/api_and_modules.py) · [`is_missing_sku_violation`](../../fixtures/violations/none_comparison.py) · [`test_py_obj_002_overloaded_equality_does_not_mean_absence`](../../tests/test_stage3_foundations.py)

> **实测依据** [PY-OBJ-002](../rules/PY-OBJ-002.md) · [`resolve_optional_limit`](../../examples/patterns/api_and_modules.py) · [`resolve_limit_truthy_bug`](../../fixtures/counterexamples/stage3_patterns.py) · [`test_py_obj_002_is_none_preserves_zero_and_static_fixture_executes`](../../tests/test_stage3_foundations.py)

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| `x == None` / `x != None` 误用（[PY-OBJ-002](../rules/PY-OBJ-002.md)） | Ruff `E711`（本仓库已启用并纳入 `tools.check_diagnostics` 精确 AST 跨度验收） | 逻辑上混淆 `None` 与 `0` / `[]` 的 `if not x:` / `x or default`，或使用 SQLAlchemy/NumPy 表达式重载时的有意例外 |
| 顶层字段重新赋值检查 | mypy 对 `@dataclass(frozen=True)` 和 `Final` 提供静态拦截 | frozen 对象内部嵌套 `list`/`dict` 被原地 `append`/`update` |
| 浅拷贝共享嵌套引用 | Ruff 与 mypy 均无法判断业务是否期望独立副本（[PY-OBJ-001](../rules/PY-OBJ-001.md) 为 `manual` 覆盖） | 必须依靠隔离行为测试与评审确认对象所有权与可变层级 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-OBJ-001](../rules/PY-OBJ-001.md) · [PY-OBJ-002](../rules/PY-OBJ-002.md) · [PY-OBJ-003](../rules/PY-OBJ-003.md)
- **相关规则**：[PY-FUN-001](../rules/PY-FUN-001.md)（可变默认参数共享状态）、[PY-VAL-001](../rules/PY-VAL-001.md)（`bool` 是 `int` 子类的校验陷阱）
- [第6章 类、数据模型与组合设计](./06-classes-and-data-models.md)：`dataclass(frozen=True)` 的真实不可变边界与哈希设计。

---

## 7. 权威来源

- [object.__hash__](https://docs.python.org/3.11/reference/datamodel.html#object.__hash__)（官方文档，2026-12-18 核验）

- [Python 3.15 Language Reference — Data model (Objects, values and types)](https://docs.python.org/3.15/reference/datamodel.html#objects-values-and-types)（`python-language-reference`，核验日期：`2026-12-16`）
- [Python 3.11 Standard Library — copy (Shallow and deep copy operations)](https://docs.python.org/3.11/library/copy.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — Built-in Types (Truth Value Testing & Comparisons)](https://docs.python.org/3.15/builtins/stdtypes.html#truth-value-testing)（`python-stdlib-docs`，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 出现 `copy.copy()`、`dict.copy()`、`list.copy()`、`slice[:]` 或 `dataclasses.replace()` 时，内部是否还包含可变子对象且后续会被修改？
2. 是否把 `is` 用于字符串、整数或业务值对象的相等判断？
3. 用作字典键或集合元素的自定义对象，其参与 `__hash__` 和 `__eq__` 的字段是否严格不可变？
4. `@dataclass(frozen=True)` 模型中是否混入了 `list`/`dict`/`set` 可变字段却被当成线程安全或不可变快照传递？
5. 参数或字段判空是否错误使用了 `if not x:` 或 `x or default`，从而吞掉 `0`、`""` 或显式传入的 `[]`？

---

## 补充：常用写法与取舍

把订单对象放进 set 去重，之后改了它的状态字段——如果 `__hash__` 是按字段手写的，哈希就变了。对象还在集合里，`order in seen` 却返回 False，再往里加一份也不报错。结果就是同一笔订单处理两遍：重复发货、重复退款，日志里还查不到异常，因为全程没有一处报错。值对象用 `@dataclass(frozen=True)`，相等和哈希一起生成，不用自己维护两边一致；手写 `__eq__` 就同步 `__hash__`，对不相关类型返回 `NotImplemented`。

frozen 的代价是改字段只能造新对象，别处攥着旧引用的代码看到的还是旧值——有生命周期的实体（订单从待支付走到已发货）硬套值语义反而别扭。这类对象按身份比较、拿 `order.id` 当字典键更稳妥。说白了先分清：这个对象是「一个值」还是「一个会变的东西」，再决定它能不能进集合。

相关正式规则：[PY-OBJ-003](../rules/PY-OBJ-003.md)。
