# PY-MEM-001 大规模记录处理应区分逐行读取、有界分批写出与全量结果累计的内存边界，缓存需明确淘汰与对象生命周期

## 规则元数据

```toml
id = "PY-MEM-001"
title_zh = "大规模记录处理应区分逐行读取、有界分批写出与全量结果累计的内存边界，缓存需明确淘汰与对象生命周期"
title_en = "Distinguish Streaming Reads from Unbounded Result Accumulation and Manage Cache Eviction Lifecycles Explicitly"
level = "reference"
level_zh = "参考"
chapter_number = 22
chapter_zh = "第22章 数据工程、性能与内存"
chapter_en = "Chapter 22 · Data Engineering, Performance, and Memory"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下处理大文件、长数据流或高频进程内缓存的数据管道与服务端组件。"
applicability_en = "Applies across Python 3.11–3.15 to data pipelines handling large record streams and services using in-process caches."
summary_en = "Do not equate line-by-line input reading with bounded total memory when results/errors accumulate in O(N) lists; use bounded batch flushing for large streams, and understand `lru_cache` strong-reference eviction vs `cached_property` writable-`__dict__` requirements."
verified_date = "2026-12-18"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "静态检查无法估算管道在真实输入规模、单行长度与下游累计下的峰值内存，也无法识别无界缓存键空间。",
  "真实内存与吞吐结论必须通过代表性数据集上的 `tracemalloc` / `cProfile` 实测获得，严禁编造基准比例。",
]
not_covered_en = [
  "Static tools cannot estimate peak memory across input volume, line size, and downstream accumulation or unbounded cache keys.",
  "Memory and throughput claims must come from reproducible `tracemalloc` / `cProfile` measurements rather than fabricated figures.",
]

[[examples.compliant]]
path = "examples/patterns/data_and_ai.py"
symbol = "stream_replenishment_bounded"
description_zh = "逐行读取并按固定 `batch_size` 刷出有效批次与逐条回调错误，使缓冲记录数保持在 `O(batch_size)` 上界（不含单行自身长度与下游消费存储）。"
description_en = "Streams lines with fixed `batch_size` flushing and error callbacks so in-pipeline buffered records stay bounded by `O(batch_size)`."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "accumulate_all_lines_in_memory"
description_zh = "对照方案：虽逐行读取输入，但把全部成功记录与错误记录累计保留在列表中（空间复杂度 `O(N)`）；中小规模全量汇总合理，但不适合无界大文件。"
description_en = "Contrast pattern: reads line-by-line yet retains every record and error in memory (`O(N)`), suitable for small CLI summaries but unsuitable for unbounded streams."

[[tests]]
path = "tests/test_stage3_security_web_data_ai.py"
symbol = "test_py_mem_001_a5_bounded_streaming_and_cache_lifecycle"
description_zh = "对比验证有界分批流式处理、线性累计报告、`lru_cache(maxsize=1)` 淘汰后弱引用回收以及 `cached_property` 对 `__slots__` 的限制。"

[[tests]]
path = "tests/test_order_workflow.py"
symbol = "test_import_restart_preserves_completed_lines_and_physical_numbers"
description_zh = "验证中断重读既有批次保留物理行号且不重复写入。"

[[sources]]
title = "Python 3.15 Standard Library — functools (`lru_cache` & `cached_property`)"
url = "https://docs.python.org/3.15/library/functools.html#functools.lru_cache"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "官方说明 `lru_cache` 持有键参强引用直至条目被淘汰或 `cache_clear()`，以及 `cached_property` 需要实例具备可写 `__dict__`。"

[[sources]]
title = "Python 3.15 Standard Library — tracemalloc"
url = "https://docs.python.org/3.15/library/tracemalloc.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "提供精确的 Python 内存分配快照与对比工具。"
[agent]
priority = 3
trigger_terms = ["PY-MEM-001", "大规模记录处理应区分逐行读取、有界分批写出与全量结果累计的内存边界，缓存需明确淘汰与对象生命周期", "第22章 数据工程、性能与内存", "内存上限", "内存增长", "大文件处理", "批量刷新", "lru_cache", "cached_property", "慢消费者", "一次性读进内存", "全量加载到内存", "列表越攒越大", "缓存没淘汰策略", "逐行读大文件", "处理数据内存爆了", "memory usage grows"]
preflight_zh = ["固定输入规模、记录分布、慢消费者和内存预算。", "区分输入读取、结果累计、错误累计和缓存对象生命周期。"]
required_evidence_zh = ["运行隔离验证，用大输入和慢消费者测量峰值内存、批量刷新和错误累计。", "验证缓存淘汰、强引用和对象可回收边界。"]
stop_conditions_zh = ["任何 O(N) 累计是否被允许或内存预算不清时停止。", "只看逐行读取而未测结果列表和缓存时不得宣称有界内存。"]
human_decision_zh = ["需要改变保留策略、缓存上限或数据完整性取舍时由负责人裁决。"]
```

---

## 规则正文

**【参考】** 在评估数据管道与进程内缓存的内存生命周期时，应区分三个常被混淆的维度：

1. **逐行读取 ≠ 全链路内存有界**：若函数逐行读入却将全部成功记录与失败记录持续 `append` 进列表返回（如本仓库面向中小样本全量 JSON 报告契约的 `import_replenishment_lines`），最终对象占用仍随记录数线性增长 $O(N)$；面对无界大文件时，应采用固定批大小刷出 + 流式错误回调（如 `stream_replenishment_bounded`），并同时考虑单行大小与下游消费方的驻留；
2. **准确理解实例方法上的 `@functools.lru_cache`**：缓存字典持有包含 `self` 在内的参数强引用，**只要条目仍留在缓存中实例就不会被回收，但条目因 `maxsize` 淘汰或显式调用 `cache_clear()` 后，在无其他强引用时实例仍可被正常回收**——真正导致长期滞留的风险在于无界 `maxsize=None`（`@cache`）或缓存容量过大/低淘汰率；
3. **准确理解 `@functools.cached_property` 的限制**：它将缓存值写入实例自身的 `__dict__`，从而随实例销毁自动回收，但**要求类具备可写 `__dict__`**，不能直接用于未包含 `"__dict__"` 的 `__slots__` 类（包括 `@dataclass(slots=True)`）。

---

## 设计理由

1. **避免误判空间复杂度**：对 10,000 行交替合法与非法记录，全量累计报告仍会保留 5,000 条有效对象与 5,000 条错误对象；只有当业务输出端同样流式写出/消费时，管道内存才受控于 `batch_size` 与单行长度。
2. **避免对缓存机制做不准确的绝对化表述**：将 `lru_cache` 说成“实例永远无法回收”不符合 Python 真实行为；清晰说明强引用持有期、淘汰、`cache_clear()` 与 `__slots__` 约束才能指导正确的工程选型。

---

## 违规反例

对照方案（适合有界中小规模完整摘要，不适合 GB 级无界流）：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `accumulate_all_lines_in_memory`）。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#accumulate_all_lines_in_memory -->
```python
def accumulate_all_lines_in_memory(
    lines: Iterable[str],
) -> tuple[list[ReplenishmentRecord], list[ImportErrorRecord]]:
    """Contrast example for PY-MEM-001 (A5): retains every record & error linearly (O(N))."""
    records: list[ReplenishmentRecord] = []
    errors: list[ImportErrorRecord] = []
    for line_no, raw in enumerate(lines, start=1):
        outcome = parse_replenishment_line(line_no, raw)
        if isinstance(outcome, ReplenishmentRecord):
            records.append(outcome)
        elif isinstance(outcome, ImportErrorRecord):
            errors.append(outcome)
    return records, errors
```

---

## 合规正例

有界流式方案：[`examples/patterns/data_and_ai.py`](../../examples/patterns/data_and_ai.py)（函数 `stream_replenishment_bounded`；同文件另提供 Python 3.11+ `iter_batches` 与 `CachedOrderStats`）。

<!-- sync-code: examples/patterns/data_and_ai.py#stream_replenishment_bounded -->
```python
def stream_replenishment_bounded(
    lines: Iterable[str],
    *,
    batch_size: int,
    on_batch: Callable[[tuple[ReplenishmentRecord, ...]], None],
    on_error: Callable[[ImportErrorRecord], None],
) -> StreamingBatchSummary:
    """Stream replenishment JSONL lines with O(batch_size) record buffering.

    Ref: PY-MEM-001. Unlike ``import_replenishment_lines`` (which accumulates all
    ``records`` and ``errors`` in memory to produce the full CLI JSON summary),
    this streaming pipeline flushes each bounded batch of valid records to
    ``on_batch`` and dispatches each error immediately to ``on_error`` so
    in-process buffer size stays bounded by ``batch_size`` (plus single-line size).
    """
    if batch_size < 1:
        raise ValueError("batch_size must be >= 1")

    total_lines = 0
    succeeded = 0
    failed = 0
    blanks = 0
    batches_emitted = 0
    peak_batch = 0
    current_batch: list[ReplenishmentRecord] = []

    for line_number, raw_line in enumerate(lines, start=1):
        total_lines += 1
        outcome = parse_replenishment_line(line_number, raw_line)
        if outcome is None:
            blanks += 1
            continue
        if isinstance(outcome, ReplenishmentRecord):
            current_batch.append(outcome)
            succeeded += 1
            if len(current_batch) >= batch_size:
                if len(current_batch) > peak_batch:
                    peak_batch = len(current_batch)
                on_batch(tuple(current_batch))
                batches_emitted += 1
                current_batch.clear()
        else:
            failed += 1
            on_error(outcome)

    if current_batch:
        if len(current_batch) > peak_batch:
            peak_batch = len(current_batch)
        on_batch(tuple(current_batch))
        batches_emitted += 1
        current_batch.clear()

    return StreamingBatchSummary(
        total_lines_read=total_lines,
        succeeded_count=succeeded,
        failed_count=failed,
        blank_lines_skipped=blanks,
        batches_emitted=batches_emitted,
        peak_batch_records=peak_batch,
    )
```

---

## 适用边界与例外

1. **受控小规模全量 CLI/API 报告契约**：如本仓库补货单 CLI 明确要求输出包含全部 `records` 与 `errors` 的单份 JSON 报告，在输入规模有界时采用线性累计完全合理，只需如实说明其空间复杂度边界。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。

---

## 对应自动化测试

- [`test_import_restart_preserves_completed_lines_and_physical_numbers`](../../tests/test_order_workflow.py) 验证中断重读既有批次保留物理行号且不重复写入。

- [`tests/test_stage3_security_web_data_ai.py`](../../tests/test_stage3_security_web_data_ai.py)（`test_py_mem_001_a5_bounded_streaming_and_cache_lifecycle`）：验证 `iter_batches`、有界分批流式处理、线性累计对照、`lru_cache(maxsize=1)` 弱引用淘汰回收及 `cached_property` 与 `__slots__` 的 `TypeError` 边界。

---

## 权威来源

- [Python 3.15 Standard Library — `functools.lru_cache` & `cached_property`](https://docs.python.org/3.15/library/functools.html#functools.lru_cache)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — `tracemalloc`](https://docs.python.org/3.15/library/tracemalloc.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
