# PY-ASY-002 异步批量并发应同时限制并发执行槽位与任务创建规模，禁止无界扇出或在事件循环中直接阻塞

## 规则元数据

```toml
id = "PY-ASY-002"
title_zh = "异步批量并发应同时限制并发执行槽位与任务创建规模，禁止无界扇出或在事件循环中直接阻塞"
title_en = "Bound Both Active Concurrency and Created Task Count in Async Batches; Avoid Event-Loop Blocking"
level = "recommended"
level_zh = "推荐"
chapter_number = 14
chapter_zh = "第14章 异步编程与结构化并发"
chapter_en = "Chapter 14 · Async Programming and Structured Concurrency"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下需要对大批量或流式输入发起异步并发处理的 `asyncio` 任务管道。"
applicability_en = "Applies across Python 3.11–3.15 to `asyncio` pipelines processing large or streaming batches concurrently."
summary_en = "Recognize that `asyncio.Semaphore` alone only caps critical-section concurrency without limiting pre-created task count; pair fixed workers inside `asyncio.TaskGroup` with a bounded `asyncio.Queue` for backpressure. Abort and drain the batch on cancellation or failure. Retaining all results costs O(N)."
verified_date = "2026-12-17"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "Ruff 与 mypy 无法判断异步批处理是否一次性创建了数十万个待调度 `Task` 对象，也无法全面识别间接调用同步阻塞 I/O 的路径。",
]
not_covered_en = [
  "Neither Ruff nor mypy can detect unbounded task pre-allocation or indirect synchronous blocking I/O inside `async def` call chains.",
]

[[examples.compliant]]
path = "examples/patterns/concurrency_and_net.py"
symbol = "run_bounded_async_batch"
description_zh = "以固定数量 Worker 消费有界 `asyncio.Queue` 并由 `TaskGroup` 管理取消与清理，同时限制在途并发数与已创建任务数。"
description_en = "Uses a fixed worker pool consuming a bounded `asyncio.Queue` inside `TaskGroup`, bounding both active concurrency and task allocation."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "run_unbounded_task_fanout"
description_zh = "对照反例：仅套 `Semaphore` 却循环预先为全部 N 个元素创建 N 个任务，面对百万级流式输入时任务对象本身会撑爆内存。"
description_en = "Applies `Semaphore` while still pre-creating all N tasks upfront, which exhausts memory on large streams."

[[tests]]
path = "tests/test_stage3_concurrency_and_net.py"
symbol = "test_py_asy_002_bounded_worker_queue_limits_both_concurrency_and_task_count"
description_zh = "验证固定工作池同时将峰值并发与工作任务数严格限制为 `max_concurrency`，对比预先创建全部任务的差异。"

[[tests]]
path = "tests/test_stage3_concurrency_and_net.py"
symbol = "test_py_asy_002_cancel_or_fault_drains_pool"
description_zh = "消费者取消、批次取消与普通失败均收回任务。"

[[tests]]
path = "tests/test_stage3_concurrency_and_net.py"
symbol = "test_gather_returns_distinct_failure_and_control_results"
description_zh = "区分 gather 的成功、普通异常与取消结果。"

[[sources]]
title = "Python 3.15 — asyncio queues"
url = "https://docs.python.org/3.15/library/asyncio-queue.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-17"
note_zh = "有限容量的队列满时 put 等待可用空间。"

[[sources]]
title = "Python 3.15 Standard Library — asyncio Synchronization Primitives (`Semaphore`)"
url = "https://docs.python.org/3.15/library/asyncio-sync.html#asyncio.Semaphore"
kind = "python-stdlib-docs"
verified_date = "2026-12-17"
note_zh = "官方文档明确 `Semaphore` 控制进入临界区的并发数，而流控背压需配合有界队列或固定工作池控制任务总量。"

[[sources]]
title = "Python 3.15 Standard Library — asyncio TaskGroup"
url = "https://docs.python.org/3.15/library/asyncio-task.html#task-groups"
kind = "python-stdlib-docs"
verified_date = "2026-12-17"
note_zh = "结构化并发 `TaskGroup` 保证退出块前所有工作协程均已完成或清理。"
[agent]
priority = 2
trigger_terms = ["第14章 异步编程与结构化并发", "PY-ASY-002", "异步批量并发应同时限制并发执行槽位与任务创建规模，禁止无界扇出或在事件循环中直接阻塞", "并发上限", "有界并发", "无界扇出", "任务创建规模", "并发槽位", "bounded concurrency", "批量并发", "并发限制", "限制并发", "任务并发", "并发任务", "asyncio.Semaphore", "阻塞事件循环", "事件循环被堵住", "一下开太多任务", "unbounded fan-out", "并发打爆下游", "信号量限并发"]
preflight_zh = ["确认任务总量、并发槽位、排队上限、单任务超时和取消契约。", "识别阻塞调用、外部副作用和创建规模与执行规模的差异。"]
required_evidence_zh = ["运行隔离验证，用受控任务量核对同时执行数、排队上限、超时和取消统计。", "证明阻塞调用已隔离，并核对部分失败后的任务与副作用状态。"]
stop_conditions_zh = ["并发边界、背压或阻塞调用归属不清时停止。", "只测小样本而未证明规模上限时不得宣称有界。"]
human_decision_zh = ["需要改变吞吐、队列或外部副作用策略时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 批量异步处理不确定规模的输入流时，应同时控制**并发执行槽位**与**已创建的协程/任务总数**：使用固定数量 Worker 配合有界 `asyncio.Queue(maxsize=...)` 与 `asyncio.TaskGroup` 形成背压，并在异步路径中避免直接调用阻塞 I/O 或重 CPU 计算（必要时经 `asyncio.to_thread` / 进程池卸载）。

---

## 设计理由

1. **`Semaphore` 不自动限制已创建任务总数**：若直接对 10 万条记录 `for item in items: group.create_task(sem_guarded(item))`，虽然同一瞬间只有 `max_concurrency` 个任务在发请求，但内存中依然提前分配了 10 万个 `Task` 与协程帧，既消耗大量内存又导致上游无法感知背压。
2. **固定工作池 + 有界队列实现端到端背压**：生产者写满有界队列时自动挂起等待消费者腾出空位，限制任务和排队项数量，另计结果集空间。
3. **为何定为【推荐】**：若输入规模在业务契约上已严格有界且极小（例如固定查询 5 个下游接口），直接用 `TaskGroup` + `Semaphore` 简洁明了，无需过度设计队列架构。

---

## 违规反例

对照写法：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `run_unbounded_task_fanout`）。当输入列表很大时，`created_tasks` 的数量随输入规模 $O(N)$ 线性膨胀：

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#run_unbounded_task_fanout -->
```python
async def run_unbounded_task_fanout(
    items: list[str],
    worker_fn: Callable[[str], Awaitable[str]],
    *,
    max_concurrency: int,
) -> tuple[tuple[str, ...], int]:
    """Counterexample for PY-ASY-002: pre-creates N tasks upfront even with a Semaphore."""
    semaphore = asyncio.Semaphore(max_concurrency)
    created_tasks: list[asyncio.Task[str]] = []

    async def _guarded(item: str) -> str:
        async with semaphore:
            return await worker_fn(item)

    async with asyncio.TaskGroup() as group:
        for item in items:
            created_tasks.append(group.create_task(_guarded(item)))

    return tuple(task.result() for task in created_tasks), len(created_tasks)
```

---

## 合规正例

任务组默认允许单个子任务取消。这里要求整批完整，因此在组内用 `asyncio.wait` 观察每个已结束任务。发现取消就抛出 `CancelledError`，让任务组取消并等待其他任务，包括卡在 `put()` 的生产者。外层取消也向上传播。普通失败由任务组收集。前提是输入迭代不阻塞事件循环，工作函数配合取消。结果按输入序号完整保留，需要 O(N) 空间。

源码位置：[`examples/patterns/concurrency_and_net.py`](../../examples/patterns/concurrency_and_net.py)（函数 `run_bounded_async_batch`）。不论输入流有 12 条还是 10 万条，同时存在的 Worker 任务恒定为 `max_concurrency` 个。

<!-- sync-code: examples/patterns/concurrency_and_net.py#run_bounded_async_batch -->
```python
async def run_bounded_async_batch(
    items: Iterable[str],
    worker_fn: Callable[[str], Awaitable[str]],
    *,
    max_concurrency: int,
    queue_maxsize: int,
) -> BoundedBatchMetrics:
    """Process an async stream with BOTH bounded concurrency AND bounded task creation.

    Ref: PY-ASY-002. A bare ``Semaphore`` inside an unbounded comprehension still
    pre-allocates N tasks in memory; pairing a fixed worker pool inside
    ``asyncio.TaskGroup`` with a bounded ``asyncio.Queue`` bounds both active
    critical-section concurrency and queued/created tasks.
    """
    if max_concurrency < 1:
        raise ValueError("max_concurrency must be >= 1")
    if queue_maxsize < 1:
        raise ValueError("queue_maxsize must be >= 1")

    queue: asyncio.Queue[tuple[int, str] | None] = asyncio.Queue(maxsize=queue_maxsize)
    produced = 0
    ordered_results: dict[int, str] = {}
    active = 0
    peak_active = 0

    async def _producer() -> None:
        nonlocal produced
        for index, item in enumerate(items):
            await queue.put((index, item))
            produced += 1
        for _ in range(max_concurrency):
            await queue.put(None)

    async def _worker() -> None:
        nonlocal active, peak_active
        while True:
            entry = await queue.get()
            if entry is None:
                return
            index, item = entry
            active += 1
            peak_active = max(peak_active, active)
            try:
                ordered_results[index] = await worker_fn(item)
            finally:
                active -= 1

    async with asyncio.TaskGroup() as group:
        producer = group.create_task(_producer())
        workers = [group.create_task(_worker()) for _ in range(max_concurrency)]
        pending = {producer, *workers}
        while pending:
            done, pending = await asyncio.wait(
                pending, return_when=asyncio.FIRST_COMPLETED
            )
            # A cancelled child alone does not abort a TaskGroup. Leave its
            # body to cancel and join the others, including a blocked put().
            if any(task.cancelled() for task in done):
                raise asyncio.CancelledError

    # Results cost O(N). Index the full input range so a gap cannot pass silently.
    ordered = tuple(ordered_results[idx] for idx in range(produced))
    return BoundedBatchMetrics(
        results=ordered,
        peak_active_workers=peak_active,
        worker_task_count=len(workers),
    )
```

---

## 适用边界与例外

1. **明确小规模固定集合**：例如对 2–10 个独立下游并发聚合查询，直接使用 `TaskGroup` 即可，不必强行引入生产者-消费者队列。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。

---

## 对应自动化测试

- [`test_py_asy_002_cancel_or_fault_drains_pool`](../../tests/test_stage3_concurrency_and_net.py) 验证消费者取消、批次取消与普通失败均收回任务。
- [`test_gather_returns_distinct_failure_and_control_results`](../../tests/test_stage3_concurrency_and_net.py) 验证区分 gather 的成功、普通异常与取消结果。

- [`tests/test_stage3_concurrency_and_net.py`](../../tests/test_stage3_concurrency_and_net.py)（`test_py_asy_002_bounded_worker_queue_limits_both_concurrency_and_task_count`）：实测工作池任务数、峰值并发数及输出保序。

---

## 权威来源

- [Python 3.15 Standard Library — `asyncio.Semaphore`](https://docs.python.org/3.15/library/asyncio-sync.html#asyncio.Semaphore)（`python-stdlib-docs`，核验日期：`2026-12-17`）
- [Python 3.15 Standard Library — `asyncio.TaskGroup`](https://docs.python.org/3.15/library/asyncio-task.html#task-groups)（`python-stdlib-docs`，核验日期：`2026-12-17`）
- [Python 3.15 — asyncio queues](https://docs.python.org/3.15/library/asyncio-queue.html)（`python-stdlib-docs`，核验日期：`2026-12-17`）
