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
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Use executemany/bulk APIs and reuse connections/sessions; per-item round trips dominate latency at scale."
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
symbol = "insert_users_batched"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "insert_users_one_by_one_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_per_002_batched_insert"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — sqlite3"
url = "https://docs.python.org/3/library/sqlite3.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 3
trigger_terms = ["PY-PER-002", "批量操作应合并往返：批量写、预取与连接复用优先于逐条调用", "第22章 数据工程、性能与内存", "批量操作", "executemany", "连接复用", "往返次数", "bulk", "逐条插入太慢", "循环里查数据库", "逐条调用接口", "批量插入", "批量写入", "batch insert"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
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

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `insert_users_batched`）。

<!-- sync-code: examples/patterns/extended_rules.py#insert_users_batched -->
```python
def insert_users_batched(conn: sqlite3.Connection, rows: list[tuple[str, str]]) -> None:
    """Insert many rows with one executemany. Ref: PY-PER-002."""
    conn.executemany("INSERT INTO users VALUES (?, ?)", rows)
```

---

## 适用边界与例外

1. 强一致逐条确认的支付类操作按契约逐条，但仍复用连接。
2. 小量（个位数）操作不必为批量而批量，保持代码简单。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_per_002_batched_insert` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — sqlite3](https://docs.python.org/3/library/sqlite3.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
