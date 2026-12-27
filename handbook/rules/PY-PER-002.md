# PY-PER-002 批量操作应合并往返：批量写、预取与连接复用优先于逐条调用

## 规则元数据

```toml
id = "PY-PER-002"
title_zh = "批量操作应合并往返：批量写、预取与连接复用优先于逐条调用"
title_en = "Batch Round Trips: Bulk Writes, Prefetching, and Connection Reuse over Per-item Calls"
level = "reference"
level_zh = "参考"
chapter_number = 22
chapter_zh = "第22章 数据工程、性能与内存"
chapter_en = "Chapter 22 · Data Engineering, Performance, and Memory"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "批量读写数据库或调 HTTP 的地方；个位数的小量操作不必为批量而批量，支付类逐条确认按契约来。"
applicability_en = "Bulk database or HTTP work; handful-sized operations need not batch for its own sake, and per-item payment confirmation follows its contract."
summary_en = "Use executemany/bulk APIs and reuse connections/sessions; per-item round trips dominate latency at scale."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具数不出运行时往返次数，批大小对锁持有和失败重做的影响要结合数据量估。",
]
not_covered_en = [
  "Tools cannot count runtime round trips; batch-size effects on lock hold time and redo cost depend on volume.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "insert_users_batched"
description_zh = "insert_users_batched 用一次 executemany 写完一批用户，往返从 N 次压到一次。"
description_en = "insert_users_batched writes a batch of users with one executemany, collapsing N round trips into one."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "insert_users_chunked"
description_zh = "批量写按上限分片，兼顾往返与失败重做成本。"
description_en = "Batch writes in capped chunks; returns chunk count."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "insert_users_one_by_one_unsafe"
description_zh = "insert_users_one_by_one_unsafe 循环里逐条 execute，行数越多往返延迟叠得越高。"
description_en = "insert_users_one_by_one_unsafe executes row by row in a loop, stacking round-trip latency as rows grow."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "insert_users_unbounded_batch_unsafe"
description_zh = "整批一把梭，没有批大小上限。"
description_en = "Counterexample for PY-PER-002: one giant batch, no chunk cap."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_per_002_batched_insert"
description_zh = "批量插入后行数对得上，逐条反例也能写对、差别在往返次数而不在结果。"

[[sources]]
title = "Python Standard Library — sqlite3"
url = "https://docs.python.org/3/library/sqlite3.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "sqlite3 文档的 executemany：批量写的标准姿势，连接复用与池配置同理适用于 HTTP。"
[agent]
priority = 3
trigger_terms = ["第22章 数据工程、性能与内存", "PY-PER-002", "批量操作应合并往返：批量写、预取与连接复用优先于逐条调用", "批量操作", "executemany", "连接复用", "往返次数", "bulk", "逐条插入太慢", "循环里查数据库", "逐条调用接口", "批量插入", "批量写入", "batch insert"]
preflight_zh = ["先数现在一次任务发多少次往返、每次等多久，确认瓶颈真在往返而不是单条处理本身。", "批大小上限和分片方式先定：兼顾吞吐、锁持有时间和失败后重做多少。"]
required_evidence_zh = ["测试或日志里往返次数有计数能证明从逐条降到了批量，连接是复用的会话或池而不是每请求新建。", "超大批量分片提交的用例跑过，中途失败只需重做当前片。"]
stop_conditions_zh = ["业务要求逐条确认且失败语义不允许整批回滚时停下，先定逐条与批量的边界再写。", "池大小和超时没人能给出依据、只能拍脑袋时停下，先压测或查下游容量。"]
human_decision_zh = ["批大小、池上限、超时数值由负责人在吞吐与下游压力之间拍板。"]
```

---

## 规则正文

**【参考】** 批量操作应合并往返：批量写、预取与连接复用优先于逐条调用。

1. 批量写入用 `executemany`/批量 API，批量读取用 `IN`/预取，不应循环里逐条往返数据库或 HTTP。
2. HTTP/数据库连接复用会话与连接池，不应每请求新建连接；池大小与超时显式配置。
3. 批大小有上限并可调，超大批量分片提交，兼顾吞吐、锁持有与失败重做成本。

---

## 设计理由

1. 往返延迟通常比单条处理贵几个数量级，逐条调用是批量场景的第一瓶颈。
2. 连接新建含握手与认证成本，高频新建还会耗尽端口/连接数。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `insert_users_one_by_one_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#insert_users_one_by_one_unsafe -->
```python
def insert_users_one_by_one_unsafe(
    conn: sqlite3.Connection, rows: list[tuple[str, str]]
) -> None:
    """Counterexample for PY-PER-002: one round trip per row."""
    for row in rows:
        conn.execute("INSERT INTO users VALUES (?, ?)", row)
```

<!-- sync-code: fixtures/counterexamples/extended_rules.py#insert_users_unbounded_batch_unsafe -->
```python
def insert_users_unbounded_batch_unsafe(
    conn: sqlite3.Connection, rows: list[tuple[str, str]]
) -> int:
    """Counterexample for PY-PER-002: one giant batch, no chunk cap."""
    conn.executemany("INSERT INTO users VALUES (?, ?)", rows)
    return 1
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `insert_users_batched`）。

<!-- sync-code: examples/patterns/extended_rules.py#insert_users_batched -->
```python
def insert_users_batched(conn: sqlite3.Connection, rows: list[tuple[str, str]]) -> None:
    """Insert many rows with one executemany. Ref: PY-PER-002."""
    conn.executemany("INSERT INTO users VALUES (?, ?)", rows)
```

<!-- sync-code: examples/patterns/extended_rules.py#insert_users_chunked -->
```python
def insert_users_chunked(
    conn: sqlite3.Connection, rows: Sequence[tuple[str, str]], *, chunk_size: int
) -> int:
    """Batch writes in capped chunks; returns chunk count. Ref: PY-PER-002."""
    if type(chunk_size) is not int or chunk_size <= 0:
        raise ValueError("chunk_size must be a positive int")
    chunks = 0
    for start in range(0, len(rows), chunk_size):
        conn.executemany(
            "INSERT INTO users VALUES (?, ?)", rows[start : start + chunk_size]
        )
        chunks += 1
    return chunks
```

---

## 适用边界与例外

1. 强一致逐条确认的支付类操作按契约逐条，但仍复用连接。
2. 小量（个位数）操作不必为批量而批量，保持代码简单。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具数不出运行时往返次数，批大小对锁持有和失败重做的影响要结合数据量估。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_per_002_batched_insert`：批量插入后行数对得上，逐条反例也能写对、差别在往返次数而不在结果。

---

## 权威来源

- [Python Standard Library — sqlite3](https://docs.python.org/3/library/sqlite3.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
