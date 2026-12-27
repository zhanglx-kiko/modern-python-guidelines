# 第4章 集合、迭代器与生成器

> **本章关联正式规则**：
> - [PY-ITR-001 一次性迭代器不得在未明确物化或重放契约下被重复消费](../rules/PY-ITR-001.md)（【强制】）
> - [PY-ITR-002 生成器与迭代器资源应显式关闭，优先用上下文管理器管理生命周期](../rules/PY-ITR-002.md)（【推荐】）

## 1. 本章解决什么工程问题

集合与迭代协议是 Python 代码写得最频繁的部分，也是静默漏数据和性能退化的重灾区。实际工程中高频故障包括：

1. **一次性迭代器被静默耗尽**：函数签名接受宽泛的 `Iterable[T]`，内部先遍历一次计数或校验，再遍历第二次做业务导入；传入 `list` 时单元测试全绿，线上换成长流生成器或文件句柄后，第二次遍历静默拿到空序列。
2. **容器选型与查找复杂度失配**：在循环中反复用 `if sku in existing_list:` 做线性成员检查，数据规模一增长就从毫秒退化到分钟。
3. **遍历期间原地修改集合**：在 `for item in items:` 循环里调用 `items.remove(item)` 或删除字典键，轻则跳过相邻元素造成漏处理，重则抛出 `RuntimeError: dictionary changed size during iteration`。
4. **生成器与资源生命周期错配**：把打开的文件句柄或数据库连接藏在生成器内部，但调用方提前 `break` 或未消费完生成器，导致资源释放时机不可控。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 全版本。
- **关键语言事实**：
  - Python 3.7+ 语言规范正式保证 `dict` 保持键的插入顺序（[Python 3.15 Built-in Types — Mapping Types](https://docs.python.org/3.15/builtins/stdtypes.html#mapping-types-dict-frozendict)；链接指向 3.15 文档，锚点里的 `frozendict` 是 3.15 才有的内置类型，3.11–3.14 没有，别照着锚点名就用，`dict` 保序这条与版本无关）；
  - `set` **不保证**稳定的逻辑排序或跨进程一致迭代顺序。字符串、`bytes` 的哈希受随机化 `PYTHONHASHSEED` 影响，换个进程顺序就可能变；整数哈希不随机化（`hash(n)` 基本就是 `n` 本身），整数集合的顺序看起来次次一样，那也只是哈希表槽位排出来的结果，插入、删除、扩容都会改它，照样不能当契约用；
  - `itertools.batched` 自 Python `3.12` 引入，需兼容 Python `3.11` 的通用源码不应直接调用 `itertools.batched`，可用 `itertools.islice` 组合实现等价分批。

---

## 3. 核心工程决策

### 3.1 `list`、`tuple`、`set`、`dict` 的语义与性能选型

| 容器类型 | 核心语义与契约 | 典型操作特性 | 适用场景与常见误区 |
| --- | --- | --- | --- |
| `list` | 可变、有序、通常承载同质元素序列 | 尾部追加均摊 $O(1)$，成员查找 `in` 与头部弹出 `pop(0)` 为 $O(n)$ | 需要按顺序增删的动态序列；队列应改用 `collections.deque` |
| `tuple` | 不可变序列，可承载定长异质记录或只读同质快照 | 内存开销低于 `list`，元素均可哈希时可作字典键 | 返回只读序列、固定结构坐标、值对象字段；单元素元组别漏写逗号 `(x,)` |
| `set` / `frozenset` | 无序去重集合 | 哈希成员查找平均 $O(1)$ | 高频成员判断、集合交并差；**不可依赖其遍历顺序** |
| `dict` | 键唯一、保留插入顺序的键值映射 | 平均 $O(1)$ 查找与更新 | 索引查找、保序去重（`dict.fromkeys(seq)`） |

只消费一次可接收 `Iterable[T]`。需要长度、成员判断与遍历时可选 `Collection[T]`，按位置读取则选 `Sequence[T]`。两次扫描若要得到同一批数据，还要约定顺序和版本。重新打开同一路径可能读到已更新的文件。

### 3.2 可迭代对象（`Iterable`）与迭代器（`Iterator`）的本质区别（关联 `PY-ITR-001`）

- **`Iterable`**：实现 `__iter__()`（或序列 `__getitem__`），每次调用 `iter(obj)` 理论上可以返回新的迭代器（如 `list`、`tuple`、`range`），但也**包含一次性 `Iterator` 作为其子类型**（因为每个 `Iterator` 的 `__iter__()` 返回 `self`）。
- **`Iterator`**：同时实现 `__iter__()`（返回 `self`）与 `__next__()`，内部维护消费游标。生成器表达式 `(x for x in ...)`、`yield` 生成器函数、`map`/`filter`/`zip`、文件对象 `TextIO` 都是一次性的。`dict.values()` 本身是视图，可以反复迭代、每次 `iter()` 给一个新迭代器；一次性的只是你手里拿到的那个迭代器，别把 `it = iter(d.values())` 遍历两遍还指望第二遍有数据——**一旦走到 `StopIteration`，再次遍历只会立刻返回空，不会报错！**

**工程权衡——切勿机械“一律转 `list`”**：
1. **优先单次流式归约**：如果业务只需统计数量并收集结果或聚合指标，在一次 `for` 循环中同步完成计数、校验与输出，既避免耗尽，又保持 $O(1)$ 额外输入缓冲开销（见 [PY-ITR-001](../rules/PY-ITR-001.md)）。
2. **何时显式物化为 `tuple`/`list`**：当业务明确需要多趟算法（例如先算总和再算每项占比）且输入规模受控时，在入口处显式物化并标注 `Sequence[T]`，或在有界批量下转为 `tuple`。
3. **何时改为可重放来源**：当数据量达到百万行甚至 GB 级文件且必须两趟处理时，应传递文件路径或“返回新迭代器的工厂函数 `Callable[[], Iterator[T]]`”，而不是把整个大文件全量读进内存。

### 3.3 遍历期间禁止原地修改正在迭代的集合

- **字典与集合**：在迭代期间增删键或元素，可能引发 `RuntimeError`，也可能无异常地漏项或看到新项。即使先删后加、长度不变，也不能依赖检查一定触发或集合顺序固定。需要删除时先收集键，或构造新字典 `{k: v for k, v in d.items() if keep(k, v)}`。参见 [Python 3.15 字典视图](https://docs.python.org/3.15/builtins/stdtypes.html#dictionary-view-objects)（2026-12-17 核验）。
- **列表更隐蔽**：遍历 `list` 时调用 `remove()` 或 `del items[i]` 不会抛异常，而是让后续元素左移一位，导致迭代器**静默跳过紧邻的下一个元素**。正确做法是使用列表推导式重建新列表，或确需原地更新调用方列表时采用切片赋值 `items[:] = [x for x in items if keep(x)]`。

### 3.4 推导式可读性与无副作用原则

- **适用边界**：单层映射与简单过滤使用列表/字典/集合推导式（或生成器表达式），清晰且通常比手动 `append` 更简洁。
- **禁止滥用**：
  - 禁止仅为了执行副作用（例如 `[send_alert(x) for x in items]`）而写列表推导式——它既浪费内存构造全是 `None` 的垃圾列表，又误导读者以为结果有用途；副作用循环用显式 `for` 语句；
  - 超过两层嵌套或包含复杂多分支条件表达式的推导式应改写为普通 `for` 循环或具名辅助函数。

### 3.5 惰性生成器的资源生命周期边界

当生成器内部使用 `with open(...) as handle:` 逐行 `yield` 时：
- 只要生成器被消费完毕，或被垃圾回收，或调用方使用 `contextlib.closing(gen)` 显式关闭，`with` 块就会触发关闭；
- **风险点**：如果调用方提前 `break` 出循环，且生成器对象仍被外层变量引用（或处于循环引用/非 CPython 的延迟 GC 环境中），文件句柄或数据库连接不会立刻关闭！
- **稳妥设计**：由调用方持有 `with` 上下文并把文件句柄传入纯流式处理函数（如本仓库 [`examples/replenishment/importer.py`](../../examples/replenishment/importer.py) 中 `import_replenishment_file` 用 `with file_path.open(...) as handle:` 包裹 `import_replenishment_lines(handle)`），或在必须由生成器持有资源时，要求调用方通过 `contextlib.closing()` 显式管理关闭。

### 3.6 排序、去重与顺序契约

1. `list.sort()` 原地排序并返回 `None`。`sorted(iterable)` 新建列表，会耗尽一次性输入并占用与结果规模相关的内存。两种排序都保留相同键元素的相对顺序。
2. **显式提供 `key` 函数**：排序自定义对象时使用 `key=lambda r: (r.sku, r.line_number)` 或 `operator.attrgetter`，避免直接比较混合类型导致 `TypeError`。
3. **保序去重**：不要用 `list(set(items))` 去重——它会打乱原有顺序；若元素可哈希且需要保持首次出现顺序，使用 `list(dict.fromkeys(items))`。

---

## 4. 实战案例：先统计再导入导致补货记录静默丢失

对应 [PY-ITR-001](../rules/PY-ITR-001.md)，正反例对照如下：

- **反例源码**：[`fixtures/counterexamples/stage2_rule_gaps.py`](../../fixtures/counterexamples/stage2_rule_gaps.py) 中的 `count_then_collect_exhausts_iterator` 接收 `Iterable[str]`，先执行 `total = sum(1 for _ in lines)` 统计总行数，再遍历 `lines` 收集合法 SKU。传入列表 `["A001", "B002"]` 时返回 `(2, ["A001", "B002"])`；但传入生成器 `(sku for sku in ["A001", "B002"])` 时，第一次遍历已将生成器耗尽，第二次循环零次执行，**静默返回 `(2, [])`**！
- **正例源码**：[`examples/patterns/core_patterns.py`](../../examples/patterns/core_patterns.py) 中的 `count_and_collect_valid_skus` 在单次遍历内同时完成行数统计与有效 SKU 收集，无论输入是 `list`、`tuple`、文件流还是生成器，都能稳定产出完全一致的结果且无需提前物化整个流。
- **自动化验证**： [`tests/test_rule_py_itr_001.py`](../../tests/test_rule_py_itr_001.py)（空生成器、普通生成器、列表对照与反例耗尽）

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| 将生成器传入标注为 `Sequence[T]` 的函数 | mypy 静态类型检查会可靠报 `arg-type` | 函数误将需要多次遍历的参数标注为 `Iterable[T]` |
| 单一函数内两次遍历同一个 `Iterable[T]` 参数 | Ruff 与 mypy 均无法可靠检测（[PY-ITR-001](../rules/PY-ITR-001.md) 为 `manual` 覆盖） | 必须通过传入真实生成器/一次性迭代器的单元测试与评审把关 |
| 遍历期间修改列表、生成器泄露文件句柄 | 静态工具无法通用判定 | 需结合边界单测与资源生命周期评审 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-ITR-001](../rules/PY-ITR-001.md) · [PY-ITR-002](../rules/PY-ITR-002.md)
- [第10章 日志、上下文与资源生命周期](./10-logging-context-and-resources.md)：`contextlib.closing`、`ExitStack` 与资源所有权。
- [第22章 数据工程、性能与内存](./22-data-performance-and-memory.md)：大文件流式分批处理与内存上限控制。

---

## 7. 权威来源

- [collections.abc.Collection](https://docs.python.org/3.11/library/collections.abc.html#collections.abc.Collection) · [sorted](https://docs.python.org/3.11/library/functions.html#sorted)（官方文档，2026-12-18 核验）

- [Python 3.15 Standard Library — Built-in Types (Iterator Types & Mapping Types)](https://docs.python.org/3.15/builtins/stdtypes.html#iterator-types)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — collections.abc (Iterable, Iterator, Sequence)](https://docs.python.org/3.15/library/collections.abc.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — itertools](https://docs.python.org/3.15/library/itertools.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 接收 `Iterable[T]` 的函数体内是否对同一参数做了超过一次迭代（含 `sum`/`any`/`all`/`len` 转换或传给下游多个消费者）？
2. 单元测试是否只用 `list` 测试了标注为 `Iterable` 的函数，而漏测了生成器输入？
3. 高频成员判断 `x in collection` 是否误用了 `list`/`tuple` 而未转为 `set`/`frozenset`？
4. 是否存在遍历列表时原地 `remove`/`del`，或使用列表推导式执行无返回值副作用？
5. 需要保序去重的地方是否误用了 `set`，或在 3.11 兼容代码中误用了 3.12+ 的 `itertools.batched`？

---

## 补充：常用写法与取舍

在几 GB 的日志里找一行，生成器读到就 `break`——尾部的清理代码不会执行，文件句柄什么时候释放取决于引用何时消失。本地跑一次没事；长驻服务里每搜一次漏一个句柄，攒到进程文件描述符上限（常见 1024），后面所有打开文件的操作一起失败，报错位置离真正的病灶十万八千里。Windows 上更直接：文件被锁着，删不掉也改不了名。持有资源的生成器要用 `contextlib.closing` 或上下文管理器包起来，消费方提前退出也能确定关闭。

反过来，纯内存计算的生成器（比如把列表逐个加工一遍）没资源要释放，套上 closing 只是噪音。还有个中间地带：生成器在同一函数里被完整消费完、没有提前退出的路径，那清理代码本来就会跑到，不必额外仪式。判断点就一个：消费方有没有可能读一半就走。

相关正式规则：[PY-ITR-002](../rules/PY-ITR-002.md)。
