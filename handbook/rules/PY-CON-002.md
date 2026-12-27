# PY-CON-002 生产者消费者队列应有界，满时背压而非无限堆积

## 规则元数据

```toml
id = "PY-CON-002"
title_zh = "生产者消费者队列应有界，满时背压而非无限堆积"
title_en = "Producer-Consumer Queues Must Be Bounded with Backpressure"
level = "recommended"
level_zh = "推荐"
chapter_number = 13
chapter_zh = "第13章 线程、进程与共享状态"
chapter_en = "Chapter 13 · Threads, Processes, and Shared State"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "线程或任务之间传工作的队列；确有界的小批量可用无界队列但要写明上界，可丢的遥测数据才许丢弃策略。"
applicability_en = "Queues handing work between threads or tasks; provably bounded small batches may skip the bound if documented, and only droppable telemetry may use drop policies."
summary_en = "Bound queue size, block or shed load explicitly when full, and monitor depth as a health signal."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具看不出生产消费的速率差、满了该阻塞还是降级，队列深度监控有没有接也查不出来。",
]
not_covered_en = [
  "Tools cannot see producer/consumer rate mismatch or whether full should block or shed; queue-depth monitoring is invisible to them.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "make_bounded_queue"
description_zh = "make_bounded_queue 强制 maxsize 为正，0 这种无界写法直接报错，生产者能感受到背压。"
description_en = "make_bounded_queue requires a positive maxsize and rejects 0-as-unbounded, so producers feel backpressure."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "BoundedWorkQueue"
description_zh = "满时报错背压、深度可监控、关停先排空已接受任务。"
description_en = "Bounded queue with a stated full/close policy."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "make_unbounded_queue_unsafe"
description_zh = "make_unbounded_queue_unsafe 用默认无界队列，过载时任务无限堆积，最后从慢变成 OOM 崩。"
description_en = "make_unbounded_queue_unsafe uses the default unbounded queue; under overload work piles up until slow becomes OOM."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "DroppingQueueUnsafe"
description_zh = "关停直接丢掉已接受任务。"
description_en = "Counterexample for PY-CON-002: shutdown drops accepted work."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_con_002_bounded_queue"
description_zh = "有界队列装满后 full 为真且拒绝无界参数，反例的 maxsize 是 0 即无上限。"

[[sources]]
title = "Python Standard Library — queue"
url = "https://docs.python.org/3/library/queue.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "queue 文档的 maxsize 语义：0 表示无界这个坑，正是本条要求显式设上限的原因。"
[agent]
priority = 2
trigger_terms = ["第13章 线程、进程与共享状态", "PY-CON-002", "生产者消费者队列应有界，满时背压而非无限堆积", "有界队列", "背压", "queue maxsize", "backpressure", "生产者消费者", "队列无限堆积", "生产快消费慢", "队列越堆越多", "bounded queue", "队列爆内存", "消费跟不上生产"]
preflight_zh = ["先估生产和消费的速率差与突发量，队列上限设多少、满时阻塞降级还是丢低优先级，策略写明。", "关闭流程先想清：停生产、发哨兵或 join 等消费完，已接受的任务丢不丢。"]
required_evidence_zh = ["压测或模拟过载运行时队列深度封顶、内存不涨，背压传回入口而不是堆积。", "队列深度有监控，持续打满能触发扩容或限流信号。"]
stop_conditions_zh = ["业务数据不许丢又不许阻塞、还给不出容量上限时停下，先把过载策略谈定再写队列。"]
human_decision_zh = ["上限数值、满时策略、遥测类数据丢弃比例，由负责人在可靠性与成本之间拍板。"]
```

---

## 规则正文

**【推荐】** 生产者消费者队列应有界，满时背压而非无限堆积。

1. 线程/任务间队列设 `maxsize` 上限；满时生产者阻塞、降级或丢弃低优先级任务，策略写明，不无限堆积吃内存。
2. 队列深度纳入监控：持续打满说明消费端跟不上，是扩容或限流信号。
3. 关闭流程明确：停止生产、发哨兵或 `join` 等待消费完，不丢已接受任务（除非契约允许）。

---

## 设计理由

1. 无界队列把过载从「慢」变成「OOM 崩」，且崩之前延迟已经高到不可用。
2. 背压让压力传回入口，系统以可控方式变慢而不是猝死。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `make_unbounded_queue_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#make_unbounded_queue_unsafe -->
```python
def make_unbounded_queue_unsafe() -> queue.Queue[int]:
    """Counterexample for PY-CON-002: unbounded growth under overload."""
    return queue.Queue()
```

<!-- sync-code: fixtures/counterexamples/extended_rules.py#DroppingQueueUnsafe -->
```python
class DroppingQueueUnsafe:
    """Counterexample for PY-CON-002: shutdown drops accepted work."""

    def __init__(self) -> None:
        self._items: list[int] = []

    def put(self, item: int) -> None:
        self._items.append(item)

    def close_and_drain(self) -> list[int]:
        self._items.clear()
        return []
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `make_bounded_queue`）。

<!-- sync-code: examples/patterns/extended_rules.py#make_bounded_queue -->
```python
def make_bounded_queue(maxsize: int = 100) -> queue.Queue[int]:
    """Bounded queue: producers feel backpressure. Ref: PY-CON-002."""
    if maxsize <= 0:
        raise ValueError("maxsize must be positive; 0 would mean unbounded")
    return queue.Queue(maxsize=maxsize)
```

<!-- sync-code: examples/patterns/extended_rules.py#BoundedWorkQueue -->
```python
class BoundedWorkQueue:
    """Bounded queue with a stated full/close policy. Ref: PY-CON-002.

    ``put`` raises ``queue.Full`` instead of growing without bound
    (backpressure the producer must handle), ``depth`` is the number
    monitoring watches, and ``close`` drains accepted items before
    returning them -- accepted work is not dropped on shutdown.
    """

    def __init__(self, maxsize: int = 100) -> None:
        self._queue: queue.Queue[int] = make_bounded_queue(maxsize)
        self._closed = False

    def put(self, item: int) -> None:
        if self._closed:
            raise ValueError("queue is closed")
        self._queue.put_nowait(item)

    def depth(self) -> int:
        return self._queue.qsize()

    def close_and_drain(self) -> list[int]:
        self._closed = True
        drained: list[int] = []
        while True:
            try:
                drained.append(self._queue.get_nowait())
            except queue.Empty:
                return drained
```

---

## 适用边界与例外

1. 确有界的小批量任务集合可用无界队列，写明上界。
2. 丢弃策略适用于可丢的遥测类数据，业务数据默认阻塞或报错。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具看不出生产消费的速率差、满了该阻塞还是降级，队列深度监控有没有接也查不出来。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_con_002_bounded_queue`：有界队列装满后 full 为真且拒绝无界参数，反例的 maxsize 是 0 即无上限。

---

## 权威来源

- [Python Standard Library — queue](https://docs.python.org/3/library/queue.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
