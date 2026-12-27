# 第22章 数据工程、性能与内存

> **本章关联正式规则**：
> - [PY-MEM-001 大规模记录处理应区分逐行读取、有界分批写出与全量结果累计的内存边界，缓存需明确淘汰与对象生命周期](../rules/PY-MEM-001.md)（【参考】）
> - [PY-PER-001 性能优化应先测量定位热点，再改并复测，禁止凭感觉优化](../rules/PY-PER-001.md)（【推荐】）
> - [PY-PER-002 批量操作应合并往返：批量写、预取与连接复用优先于逐条调用](../rules/PY-PER-002.md)（【参考】）

## 1. 本章解决什么工程问题

Python 广泛应用于 ETL 管道、日志分析、特征加工与科学计算，但随着数据量从几千行涨到数千万行，四类典型问题会迅速把作业拖垮：

1. **全量读入内存导致 OOM**：对几 GB 的 JSONL / CSV 直接 `read_text().splitlines()` 或把整张表拉进 Python `list[dict]`，进程瞬间吃光内存被操作系统 OOM Killer 终止。
2. **暗藏 $O(n^2)$ 复杂度与无界缓存泄漏**：循环内用 `in list` 去重是实打实的 $O(n^2)$；反复字符串 `+` 拼接的复杂度取决于实现、不保证线性（见 §3.4）；在实例方法上挂无界 `@functools.lru_cache(maxsize=None)` 会长期持有 `self` 强引用，内存只涨不落。
3. **静默污染缺失值与精度**：把字符串 `"NULL"`、空串 `""`、`None`、`float("nan")` 与数值 `0` 混为一谈；在科学计算框架中不注意 `int64` 遇 `NaN` 被静默提升为 `float64` 导致长整型 ID 丢精度（超过 $2^{53}$ 的整数在 IEEE 754 `float64` 中无法保证逐个精确表示，例如 `2**53 + 1` 会丢精度，`2**53 + 2` 仍可精确表示）。
4. **“凭感觉优化”而非先测量**：未跑剖析器就牺牲可读性手写晦涩微优化，或者在批处理作业中途一条脏数据失败时直接放弃已跑数小时的进度且无法断点恢复。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 批处理作业、数据清洗脚本、ETL 管道与数值分析工程。
- **生态说明**：本章优先给出标准库（生成器、`itertools`、`array`、`tracemalloc`、`cProfile`、`timeit`）的通用方法；提及 NumPy、pandas、Polars 等数据生态时仅说明适用边界，本仓库未安装这些第三方数据处理库，也未在其上执行基准跑分。

---

## 3. 核心工程决策

### 3.1 流式读取、分批处理与迭代器内存占用

1. **文件与记录流优先逐行/分批消费，并诚实区分“流式读取”与“有界内存结果”**：
   - 本仓库 [`examples/replenishment/importer.py`](../../examples/replenishment/importer.py) 中的 `import_replenishment_lines` 虽以流式逐行迭代输入文件，但它会把所有合法 `records` 与 `errors` 全部累计进内存中的 `ImportReport`，因此总内存仍呈 **$O(N)$ 线性增长**（适合中小规模文件与单次汇报，**不适合** GB 级无界流）；
   - 当输入规模可能非常大时，必须采用**流式输入 + 有界分批输出/刷盘**（参考 [`examples/patterns/data_and_ai.py`](../../examples/patterns/data_and_ai.py) 中的 `iter_batches` 与 `stream_replenishment_bounded`）：每凑满 `batch_size` 条立刻交付给下游消费回调并清空缓冲，将管道内待处理缓冲控制在 $O(\text{batch\_size})$（同时仍受单行最大长度与下游消费者自身内存占用影响；Python 3.12+ 可用 `itertools.batched`，兼容 3.11 用 `itertools.islice`）。
2. **注意“一次性消费”约束**：流式迭代器不可重复遍历（遵守 [PY-ITR-001](../rules/PY-ITR-001.md)）；需要多指标聚合时尽量在单趟扫描中同步累计计数器、有效记录与错误统计。
3. **控制单对象内存开销**：百万级轻量记录使用 `@dataclass(frozen=True, slots=True)` 或 `NamedTuple` 可避免每个实例额外分配 `__dict__` 哈希表；纯数值大数组则应尽早交给 NumPy/Arrow 列式内存而不是保留百万个装箱的 Python `float` 对象。

### 3.2 数据清洗、缺失值语义与精度边界

1. **建立显式的数据质量门禁**：在数据进入聚合或建模前，按 [PY-VAL-001](../rules/PY-VAL-001.md) 明确区分：
   - **字段缺失**（未提供该列）；
   - **显式空值**（`None` / JSON `null`）；
   - **数值未定义**（`NaN`，注意在 IEEE 754 中 `float("nan") != float("nan")`，必须用 `math.isnan(x)` 判断！）；
   - **有效零值或空字符串**（`0`、`""`）。
2. **长整型主键与高精度金额防截断**：
   - 在 pandas / NumPy 生态中，传统浮点列遇到缺失值时会把整型 ID（如 19 位雪花订单 ID）隐式转换为 `float64`，导致低位精度永久丢失！处理标识符应显式指定字符串类型或支持空值的整型（如 pandas `Int64` / `string` dtype），处理金额则坚持使用十进制精确类型或整数分（见 [第12章](./12-time-numbers-and-precision.md)）。

### 3.3 缓存与生命周期边界

1. **不要对无界键空间使用无上限缓存**：`@functools.cache`（等价于 `lru_cache(maxsize=None)`）只适用于键集合有限且确定可预估的场景（如编译少量固定模式、读取固定币种表）。对用户 ID、请求参数、动态 URL 等开放键空间，必须设置明确上限 `maxsize` 或带 TTL/容量淘汰的受控缓存。
2. **准确理解类实例方法上 `@functools.lru_cache` 与 `@functools.cached_property` 的生命周期边界（关联 [PY-MEM-001](../rules/PY-MEM-001.md)）**：
   - `@functools.lru_cache` 将缓存表挂在函数对象（类级别）上，缓存键会持有 `self` 的强引用：**在条目被 `maxsize` LRU 淘汰、显式调用 `cache_clear()` 或函数对象释放之前**，相关实例不会被垃圾回收；尤其当使用 `maxsize=None`（或 `@functools.cache`）时，若不手动清理，实例会随进程生命周期持续滞留内存！
   - 替代方案的适用条件：优先改为接收不可变参数的模块级纯函数；或对短生命周期实例使用 `@functools.cached_property`（缓存值存入实例自身，随实例一起回收）——但**必须注意 `@functools.cached_property` 依赖实例可写的 `__dict__`**，无法直接用于未包含 `"__dict__"` 的纯 `__slots__` 类（如 `@dataclass(slots=True)` 无 `__dict__` 时会在访问阶段抛出 `TypeError`；见 [`examples/patterns/data_and_ai.py`](../../examples/patterns/data_and_ai.py) 中的 `CachedOrderStats` 与 [`tests/test_stage3_security_web_data_ai.py`](../../tests/test_stage3_security_web_data_ai.py) 实测）。
3. **警惕缓存可变返回值**：如果被缓存函数返回 `list` 或 `dict`，某个调用方修改了返回值就会污染整个缓存！缓存函数应返回不可变值（`tuple`、`frozenset`、frozen `dataclass`）。

### 3.4 算法复杂度与“先测量、再优化”纪律

优化必须遵循**量化测量 → 定位瓶颈 → 改变一处 → 复测验证**这四步，不要靠直觉猜测，也不要编造性能倍率：

| 测量目标 | 标准库工具与方法 | 适用注意 |
| --- | --- | --- |
| 微基准对比纯 Python 片段 | `timeit.Timer` / `python -m timeit` | 避免把一次性初始化混入循环；结合代表性输入规模测试 |
| CPU 热点函数与调用次数 | `cProfile` + `pstats`（或外部采样剖析器如 `py-spy`） | 区分 `tottime`（函数自身耗时）与 `cumtime`（含子调用总耗时），优先优化最顶层热点 |
| Python 内存分配峰值与增长点 | `tracemalloc.start()` + `take_snapshot()` + `compare_to()` | 可直接定位哪一行代码持续分配且未释放内存，用于排查缓存/容器泄漏 |
| 真实端到端吞吐与延迟 | 基于脱敏样本集，用 `time.perf_counter()` 记录各阶段耗时、P50/P95/P99 与峰值 RSS | 优化前后使用相同样本集、相同 Python 版本与相同硬件对比，并保留回归测试确保语义不变 |

**常见高回报算法修正**（通常远胜微观语法技巧）：
- 对 n 个键做 n 次成员查询时，逐次扫描列表最坏要比较 O(n²) 次。键可哈希、分布合理且空间足够时，先建集合再查，平均总成本可降到 O(n)。若依赖重复次数或顺序，先确认替代方案保持语义。
- 循环里反复拼字符串别指望它线性。CPython 对 `s += chunk` 有个原地扩容的优化，但只在 `s` 没有其他引用等条件满足时才生效，换个写法（`s = s + chunk`、中间结果被别处引用）或换个解释器实现，每次拼接都可能把已有内容整段拷贝一遍，拼得越长越慢、最坏 $O(n^2)$。语言层面不保证这件事，所以长拼接直接收集片段用 `"".join(parts)`，边生成边写的用 `io.StringIO`；大列表头部 `pop(0)` 同理换 `collections.deque`；
- 将数据库/网络的循环逐条往返（N+1）改为分批查询与批量写入。

### 3.5 数据处理任务的错误隔离与可恢复性

大规模数据管道必须假设“一定会出现脏记录和中途进程重启”：

1. **死信隔离（Quarantine / Dead-Letter）**：单条记录解析或校验失败时，将其原始行号、错误码与脱敏原因写入独立的错误汇总或死信文件（参考 [`examples/replenishment/importer.py`](../../examples/replenishment/importer.py) 的 `records` + `errors` 分离设计），不因 1 条坏数据丢弃 999,999 条合法数据；同时设定**最大错误率熔断阈值**（例如超过 5% 行失败时主动中止整批，防止把错误格式文件当正常数据静默跳过）。
2. **幂等输出与检查点**：长耗时作业按批次输出临时产物并记录已提交检查点（游标/批次号），失败重跑时能够从上次已验证的检查点安全续跑或按幂等键覆写，不产生重复统计行。

### 3.6 NumPy、pandas 与 Polars 的适用边界

- **标准库够用时不必引入重型数据科学栈**：中小规模 JSON/CSV 清洗、业务接口校验、轻量日志聚合直接用 Python 标准库（`csv`、`json`、`itertools`、`sqlite3`）启动极快、依赖零膨胀且部署体积小。
- **评估列式或向量化引擎**。用相同输入比较纯 Python 和候选方案，包含数据转换、缺失值处理、输出与峰值内存。先核对结果等价，再选择能满足延迟与资源预算的实现。

---

## 4. 实战案例：流式分批校验、`cached_property` 与 `tracemalloc` 定位思路（关联 `PY-MEM-001`）

分批逻辑就下面这几行，兼容 Python 3.11–3.15，不依赖 3.12+ 的 `itertools.batched`（[PY-MEM-001](../rules/PY-MEM-001.md)；完整样板与测试见 [`examples/patterns/data_and_ai.py`](../../examples/patterns/data_and_ai.py) 与 [`tests/test_stage3_security_web_data_ai.py`](../../tests/test_stage3_security_web_data_ai.py)）：

```python
# 教学正例：兼容 Python 3.11+ 的流式定长分批生成器，恒定 O(batch_size) 缓冲
from collections.abc import Iterable, Iterator
from itertools import islice
from typing import TypeVar

T = TypeVar("T")


def iter_batches(items: Iterable[T], batch_size: int) -> Iterator[tuple[T, ...]]:
    if batch_size < 1:
        raise ValueError("batch_size must be >= 1")
    iterator = iter(items)
    while batch := tuple(islice(iterator, batch_size)):
        yield batch
```

测量该处理链路内存占用的标准方法：在代表性样本（例如 10 万行测试 JSONL）运行前调用 `tracemalloc.start()`，处理完成后调用 `current, peak = tracemalloc.get_traced_memory()` 对比“全量读入 `list`”与“流式 `iter_batches`”的真实峰值字节数，并以实测数据作为工程决策依据。

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需实测与人工评审） |
| --- | --- | --- |
| 静态类型与语法检查 | Ruff + mypy | 算法复杂度退化、OOM 风险、无界 `lru_cache` 泄漏、`float64` 截断长 ID、向量化误用 |
| 性能与内存结论 | 必须通过代表性数据集上的 `cProfile` / `tracemalloc` / 压测实测得出 | 不要凭空编造加速倍率或未经测量的大规模优化 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-MEM-001](../rules/PY-MEM-001.md) · [PY-PER-001](../rules/PY-PER-001.md) · [PY-PER-002](../rules/PY-PER-002.md)
- **相关规则**：[PY-ITR-001](../rules/PY-ITR-001.md)、[PY-VAL-001](../rules/PY-VAL-001.md)
- [第4章 集合、迭代器与生成器](./04-collections-and-iterators.md)：容器复杂度选型与生成器资源生命周期。
- [第11章 文件、路径、编码与序列化](./11-files-encoding-and-serialization.md)：大文件流式逐行读取与错误隔离。

---

## 7. 权威来源

- [representation-error](https://docs.python.org/3.11/tutorial/floatingpoint.html#representation-error)（官方文档，2026-12-18 核验）

- [Python 3.15 Standard Library — itertools & functools.lru_cache](https://docs.python.org/3.15/library/functools.html#functools.lru_cache)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — cProfile & timeit](https://docs.python.org/3.15/library/profile.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — tracemalloc](https://docs.python.org/3.15/library/tracemalloc.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 处理潜在大文件或大结果集时，是否使用了流式迭代与有界分批，而非一次性读入全量内存？
2. 是否存在嵌套循环内 `in list` 线性查表、反复字符串拼接或未设上限的 `@cache`/`lru_cache`（尤其挂在类方法上）？
3. 数据清洗是否清晰区分了缺失、`None`、`NaN` 与 `0`，并防止长整型 ID 被静默转为 `float64`？
4. 批处理管道是否具备单条坏数据隔离、错误率熔断与重跑幂等策略？
5. 所有声称的性能优化是否附带了可复现的测量方法与前后对比证据，而非臆测或捏造数字？

---

## 补充：常用写法与取舍

性能优化最容易自欺欺人：凭感觉把一段 JSON 处理改快了，提交说明里写「性能提升」，其实热点根本不在那儿，接口该多慢还多慢。§3.4 那套测量步骤之外，再补两条纪律：改完把同条件复测的数字写进提交说明，没收益的改动就回退，别让代码为想象中的性能变复杂；顺序上先改算法和 IO 次数——逐条查库改批量、往返次数降下来，通常比任何微优化都管用。

测量本身也有偏差。剖析器有开销，IO 密集的代码在剖析下长得和真实运行不一样；拿一千行样本测出来的结论，放到一千万行上可能完全反过来，数据规模和分布要贴近线上。反过来，真正的热循环跑几千万次时，微优化是正当的——前提是先证明它真的是热点。

相关正式规则：[PY-PER-001](../rules/PY-PER-001.md)、[PY-PER-002](../rules/PY-PER-002.md)。
