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
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Bound queue size, block or shed load explicitly when full, and monitor depth as a health signal."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "静态检查无法完整判定本规则的业务语义，须配合行为测试与人工评审。",
]
not_covered_en = [
  "Static checks cannot fully judge this rule's semantics; behavior tests and human review are required.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "make_bounded_queue"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "make_unbounded_queue_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_con_002_bounded_queue"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — queue"
url = "https://docs.python.org/3/library/queue.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 2
trigger_terms = ["PY-CON-002", "生产者消费者队列应有界，满时背压而非无限堆积", "第13章 线程、进程与共享状态", "有界队列", "背压", "queue maxsize", "backpressure", "生产者消费者", "队列无限堆积", "生产快消费慢", "队列越堆越多", "bounded queue", "队列爆内存", "消费跟不上生产"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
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

---

## 适用边界与例外

1. 确有界的小批量任务集合可用无界队列，写明上界。
2. 丢弃策略适用于可丢的遥测类数据，业务数据默认阻塞或报错。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_con_002_bounded_queue` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — queue](https://docs.python.org/3/library/queue.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
