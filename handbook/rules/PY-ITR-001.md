# PY-ITR-001 一次性迭代器不得在未明确物化或重放契约下被重复消费

## 规则元数据

```toml
id = "PY-ITR-001"
title_zh = "一次性迭代器不得在未明确物化或重放契约下被重复消费"
title_en = "Do Not Repeatedly Consume Single-Pass Iterators Without Explicit Materialization or Replay"
level = "mandatory"
level_zh = "强制"
chapter_number = 4
chapter_zh = "第4章 集合、迭代器与生成器"
chapter_en = "Chapter 4 · Collections, Iterators, and Generators"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有接收 `Iterable` / `Iterator`、生成器或流式文件对象的处理函数与数据管道。"
applicability_en = "Applies across Python 3.11–3.15 to functions and pipelines accepting `Iterable`, `Iterator`, generators, or streaming file handles."
summary_en = "Never iterate over an `Iterable` parameter more than once unless its contract requires a reusable `Sequence`/`Collection`, or it is explicitly bounded-materialized or re-opened; prefer single-pass streaming aggregation when both counts and items are needed."
verified_date = "2026-12-18"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "Ruff 与 mypy 无法检测接收 `Iterable[T]` 的函数体内是否对同一参数执行了两次及以上迭代。",
  "仅使用 `list` 运行单元测试会完全掩盖一次性生成器被静默耗尽的运行期缺陷。",
]
not_covered_en = [
  "Neither Ruff nor mypy detects when a function typed with `Iterable[T]` iterates over the same argument more than once.",
  "Unit tests that pass only reusable lists completely mask silent exhaustion of generators and file iterators.",
]

[[examples.compliant]]
path = "examples/patterns/core_patterns.py"
symbol = "count_and_collect_valid_skus"
description_zh = "在单次遍历内同步统计总输入条数并收集非空去空白 SKU，对列表、生成器表达式与文件迭代器行为完全一致。"
description_en = "Counts total inputs and collects valid trimmed SKUs in a single pass, behaving identically for sequences, generators, and file iterators."

[[examples.violations]]
path = "fixtures/counterexamples/stage2_rule_gaps.py"
symbol = "count_then_collect_exhausts_iterator"
description_zh = "先用 `sum(1 for _ in raw_skus)` 统计总数，再二次遍历 `raw_skus` 收集 SKU，传入一次性生成器时第二次遍历静默得到空列表。"
description_en = "Counts items in a first pass via `sum(1 for _ in raw_skus)` and iterates a second time to collect SKUs, silently yielding an empty list for single-pass iterators."

[[tests]]
path = "tests/test_rule_py_itr_001.py"
symbol = "test_counterexample_silently_drops_records_when_given_single_pass_iterator"
description_zh = "证明反例在传入列表时伪装正常，但在传入一次性迭代器时静默丢失全部有效记录。"

[[tests]]
path = "tests/test_rule_py_itr_001.py"
symbol = "test_compliant_single_pass_handles_generator_and_sequence_identically"
description_zh = "证明合规单次遍历在列表、生成器函数和生成器表达式上返回完全一致的统计与记录。"

[[tests]]
path = "tests/test_rule_py_itr_001.py"
symbol = "test_compliant_single_pass_handles_empty_and_blank_iterators"
description_zh = "覆盖空迭代器与纯空白迭代器输入边界。"

[[sources]]
title = "Python 3.15 Standard Library — Built-in Types (Iterator Types)"
url = "https://docs.python.org/3.15/builtins/stdtypes.html#iterator-types"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "官方规范明确迭代器协议 `__iter__()` 返回自身，且耗尽后再次迭代保持空而不抛异常。"

[[sources]]
title = "Python 3.11 Standard Library — collections.abc (Iterable vs Iterator vs Sequence)"
url = "https://docs.python.org/3.11/library/collections.abc.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "确认 `Iterator` 是 `Iterable` 的子类型，因此标注 `Iterable[T]` 必然合法接收一次性迭代器。"

[[sources]]
title = "Lingxiao Edition Engineering Decision — Single-Pass vs Bounded Materialization vs Replay"
ref = "examples/patterns/core_patterns.py"
kind = "lingxiao-decision"
verified_date = "2026-12-16"
note_zh = "凌霄版工程决策：优先单次流式归约，不要求所有迭代器一律先转为 list；按数据规模在单次消费、显式有界物化与重放源之间合理取舍。"
[agent]
priority = 1
trigger_terms = ["第4章 集合、迭代器与生成器", "PY-ITR-001", "一次性迭代器不得在未明确物化或重放契约下被重复消费", "迭代器重复消费", "一次性迭代器", "Iterator", "Iterable", "重复遍历", "生成器耗尽", "迭代器第二次为空", "生成器第二次没数据", "遍历一遍就没了", "second pass is empty", "第二次遍历为空", "只能遍历一次"]
preflight_zh = ["确认输入是可重放 Iterable 还是一次性 Iterator。", "列出每次消费顺序、物化成本和重复读取的预期。"]
required_evidence_zh = ["运行隔离验证，重复消费同一对象并核对空结果、顺序和物化后的行为。", "在大输入对照中记录是否完整物化及其资源成本。"]
stop_conditions_zh = ["重放契约或物化内存预算不清时停止。", "只测列表而未测一次性迭代器时不得宣称可重复消费。"]
human_decision_zh = ["需要改变消费次数、缓存策略或公共迭代契约时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 任何参数声明为 `Iterable[T]` / `Iterator[T]` 或实际可能接收生成器、文件句柄、游标等一次性迭代器的函数，**严禁**在未确立明确物化或重放契约的情况下对同一输入执行多次迭代。

合规实现应当按数据规模与算法需求选择三种清晰策略之一：

1. **优先单次遍历合并处理**：若计数、校验与收集可以在一趟循环中完成，合并为单次遍历，既杜绝耗尽静默丢数据，又避免无谓缓存整个输入流；
2. **多次遍历且规模有界**。需要按位置索引时选择 `Sequence[T]`。`Collection[T]` 只承诺长度、成员测试与遍历。需要稳定快照时在内存预算内物化，并检查嵌套对象是否会变化。
3. **大流重放**。工厂每次须提供新游标，核对读取版本、顺序和过滤条件。文件名相同也可能对应不同内容。若无一致性保证，改用单遍计算或保存受控快照。

---

## 设计理由

1. **Python 迭代协议事实**：根据 Python 官方 `stdtypes` 文档，每个 `Iterator` 都实现 `__iter__()` 返回 `self`，因此 `Iterator` 是 `Iterable` 的子类型。一旦被消耗到 `StopIteration`，后续所有 `for` 循环、列表推导式、`sum()`、`any()` 都只会立刻结束而不报错。
2. **测试盲区极强**：开发人员编写单元测试时习惯传入 `["A001", "B002"]` 这种可重复遍历的 `list`，使得二次遍历缺陷在单测中完全潜伏；等到线上传入打开的文本文件或生成器管道时，就会静默产出“导入 0 条且无错误”的严重数据丢失事故。
3. **禁止机械“一律先 `list(...)`”**：盲目在每个函数开头写 `items = list(items)` 会破坏惰性流式处理的内存优势，面对 GB 级日志文件或百万行流直接引发 OOM。因此必须根据数据规模合理选择单次消费、有界物化或源重放。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage2_rule_gaps.py`](../../fixtures/counterexamples/stage2_rule_gaps.py)（函数 `count_then_collect_exhausts_iterator`）。对 `list` 返回 `(3, ["A001", "B002"])`，但对生成器返回 `(3, [])` 且没有任何异常提示。

<!-- sync-code: fixtures/counterexamples/stage2_rule_gaps.py#count_then_collect_exhausts_iterator -->
```python
def count_then_collect_exhausts_iterator(
    raw_skus: Iterable[str],
) -> tuple[int, list[str]]:
    """Counterexample for PY-ITR-001: two passes exhaust single-pass iterators.

    Works on reusable lists, yet silently returns an empty SKU list when passed
    a generator or file iterator because the first counting pass drains it.
    """
    total_seen = sum(1 for _ in raw_skus)
    valid_skus = [raw.strip() for raw in raw_skus if raw.strip()]
    return total_seen, valid_skus
```

---

## 合规正例

源码位置：[`examples/patterns/core_patterns.py`](../../examples/patterns/core_patterns.py)（函数 `count_and_collect_valid_skus`）。在单次循环中同时完成总条数计数与合法 SKU 收集，无论输入是列表、生成器还是文件句柄，结果完全一致。

<!-- sync-code: examples/patterns/core_patterns.py#count_and_collect_valid_skus -->
```python
def count_and_collect_valid_skus(
    raw_skus: Iterable[str],
) -> tuple[int, list[str]]:
    """Count total entries and collect non-empty trimmed SKUs in a single pass.

    Ref: PY-ITR-001. Consumes ``raw_skus`` exactly once so single-pass iterators
    and generators yield the same result as reusable sequences without forcing
    full input buffering upfront.
    """
    total_seen = 0
    valid_skus: list[str] = []
    for raw in raw_skus:
        total_seen += 1
        cleaned = raw.strip()
        if cleaned:
            valid_skus.append(cleaned)
    return total_seen, valid_skus
```

---

## 适用边界与例外

1. **有界小规模数据的多趟算法**：例如先计算一组（上限受控的）订单明细总金额再按比例分摊折扣，明确将入参标注为 `Sequence[T]` 并在调用边界控制批次大小，属于清晰合法的多趟设计。
2. **有意分段消费同一迭代器**：例如先用 `header = next(it)` 读取 CSV 表头，再把剩余 `it` 交给 `for row in it:` 继续消费后续行，这是同一游标的顺序续读而非错误重复遍历，应在代码中清晰表达“已消费头部”的契约。
3. **慎用 `itertools.tee`**：`itertools.tee` 会在内存缓冲两条迭代器之间的进度差，若一条完全读完另一条尚未开始，其内存开销等同于全量 `list` 物化，仅适用于两条消费进度紧密同步的滑动窗口场景。

---

## 检查工具与覆盖边界

- **工具映射**：无完整自动化静态检查器替代（`coverage = "manual"`，`requires_human_review = true`）。
- **静态辅助边界**：将需要多次遍历的参数类型改为 `Sequence[T]` 后，mypy 会拦截直接传入 `Iterator[T]` / 生成器的调用；但只要函数声明为 `Iterable[T]`，静态工具便无法发现内部二次遍历，必须由传入真实生成器的单元测试把关。

---

## 对应自动化测试

- [`tests/test_rule_py_itr_001.py`](../../tests/test_rule_py_itr_001.py)：对比验证反例对列表假绿、对生成器静默丢数据的行为，以及合规单次遍历在常规生成器、生成器表达式、列表、空输入与纯空白输入下的稳定一致结果。

---

## 权威来源

- [Python 3.15 Standard Library — Iterator Types](https://docs.python.org/3.15/builtins/stdtypes.html#iterator-types)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.11 Standard Library — collections.abc](https://docs.python.org/3.11/library/collections.abc.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- 凌霄版流式单次遍历工程决策：[`examples/patterns/core_patterns.py`](../../examples/patterns/core_patterns.py)（`lingxiao-decision`，核验日期：`2026-12-16`）
