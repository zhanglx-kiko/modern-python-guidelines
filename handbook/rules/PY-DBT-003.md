# PY-DBT-003 查询应走索引并避免 N+1：批量取数、只查所需列、分页带稳定排序

## 规则元数据

```toml
id = "PY-DBT-003"
title_zh = "查询应走索引并避免 N+1：批量取数、只查所需列、分页带稳定排序"
title_en = "Queries Should Use Indexes and Avoid N+1: Batch Fetch, Select Needed Columns, Stable Ordering"
level = "recommended"
level_zh = "推荐"
chapter_number = 16
chapter_zh = "第16章 数据库、事务与缓存一致性"
chapter_en = "Chapter 16 · Databases, Transactions, and Cache Consistency"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "查数据库的热点路径：列表拼关联数据、分页、导出；小字典表全量进内存和一次性修复脚本是例外。"
applicability_en = "Hot database read paths: lists joining related data, pagination, exports; small lookup tables and one-off repair scripts are exempt."
summary_en = "Batch related lookups with IN/joins, verify plans for hot queries, and paginate with a unique stable sort key."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具数不出运行时到底发了多少条查询，执行计划在真实数据分布下走不走索引也看不出来。",
]
not_covered_en = [
  "Tools cannot count queries actually issued at runtime or whether the plan uses an index under real data distribution.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "fetch_names_batched"
description_zh = "fetch_names_batched 用一次 IN 查询把一批 id 的名字全取回，再在内存里组装成 dict。"
description_en = "fetch_names_batched fetches all names for a batch of ids in one IN query, then assembles a dict in memory."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "recent_users"
description_zh = "只查所需列、带唯一稳定排序、行数有界。"
description_en = "Only needed columns, stable order, bounded rows."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "fetch_names_n_plus_1_unsafe"
description_zh = "fetch_names_n_plus_1_unsafe 在循环里逐个 id 查一条，id 越多往返越多，延迟随数据量线性涨。"
description_en = "fetch_names_n_plus_1_unsafe queries once per id in a loop, so round trips and latency grow linearly with the batch."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "recent_users_unsafe"
description_zh = "SELECT * 无排序无上限，大字段全拉回来再丢。"
description_en = "Counterexample for PY-DBT-003: SELECT * with no order and no bound."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_dbt_003_batched_fetch"
description_zh = "批量取数结果正确且空列表直接返回空 dict，反例逐条查也能查对、差别在往返次数。"

[[sources]]
title = "Python Standard Library — sqlite3"
url = "https://docs.python.org/3/library/sqlite3.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "sqlite3 文档的 executemany 与参数绑定是批量取数的底座，IN 占位符按元素个数生成。"
[agent]
priority = 2
trigger_terms = ["第16章 数据库、事务与缓存一致性", "PY-DBT-003", "查询应走索引并避免 N+1：批量取数、只查所需列、分页带稳定排序", "N+1", "查询优化", "慢查询", "query plan", "循环里查数据库", "全表扫描", "SELECT *", "分页结果重复", "一条一条查数据库", "循环里查库", "explain 分析查询"]
preflight_zh = ["先数这段代码一次请求发几条查询、随列表长度怎么涨，热点查询拿 EXPLAIN 看一眼计划。", "只查用得上的列先列清，大字段（正文、附件）别 SELECT * 拉回来再丢。"]
required_evidence_zh = ["改完后测试里查询条数不随列表长度增长，有日志或计数能证明，分页带唯一稳定排序键。", "EXPLAIN 结果贴出来：该走索引的走了，小表全表扫描的说明为什么这是对的计划。"]
stop_conditions_zh = ["要加索引但表已经大到加索引会锁表、或选择性太低加了也没用时停下，先评估在线变更方案。"]
human_decision_zh = ["为这个查询加不加索引、预加载到什么粒度，由负责人在写放大和读延迟之间拍板。"]
```

---

## 规则正文

**【推荐】** 查询应走索引并避免 N+1：批量取数、只查所需列、分页带稳定排序。

1. 循环里逐条查关联数据（N+1）应改为一次批量查询（`IN`/JOIN）后在内存组装；ORM 场景显式预加载。
2. 热点查询用 `EXPLAIN` 核对执行计划（小表或低选择性列全表扫描本就是对的计划，不必硬走索引）；只查所需列，禁止无界 `SELECT *` 拉回大字段再丢弃。
3. 分页与导出查询带唯一稳定排序键，避免翻页重漏；大表扫描类任务走离线或分批游标。

---

## 设计理由

1. N+1 把一次往返放大成千次，延迟随数据量线性恶化且常在生产才暴露。
2. 无索引全表扫描与无序分页是慢查询和数据不一致的常见根源。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `fetch_names_n_plus_1_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#fetch_names_n_plus_1_unsafe -->
```python
def fetch_names_n_plus_1_unsafe(
    conn: sqlite3.Connection, ids: list[str]
) -> dict[str, str]:
    """Counterexample for PY-DBT-003: one query per id."""
    result: dict[str, str] = {}
    for user_id in ids:
        row = conn.execute("SELECT name FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is not None:
            result[user_id] = str(row[0])
    return result
```

<!-- sync-code: fixtures/counterexamples/extended_rules.py#recent_users_unsafe -->
```python
def recent_users_unsafe(conn: sqlite3.Connection) -> list[tuple[object, ...]]:
    """Counterexample for PY-DBT-003: SELECT * with no order and no bound."""
    return conn.execute("SELECT * FROM users").fetchall()
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `fetch_names_batched`）。

<!-- sync-code: examples/patterns/extended_rules.py#fetch_names_batched -->
```python
def fetch_names_batched(conn: sqlite3.Connection, ids: list[str]) -> dict[str, str]:
    """Fetch many rows in one query. Ref: PY-DBT-003."""
    if not ids:
        return {}
    marks = ",".join("?" for _ in ids)
    rows = conn.execute(
        f"SELECT id, name FROM users WHERE id IN ({marks})", ids
    ).fetchall()
    return {str(r[0]): str(r[1]) for r in rows}
```

<!-- sync-code: examples/patterns/extended_rules.py#recent_users -->
```python
def recent_users(conn: sqlite3.Connection, limit: int) -> list[tuple[str, str]]:
    """Only needed columns, stable order, bounded rows. Ref: PY-DBT-003."""
    if type(limit) is not int or limit <= 0:
        raise ValueError("limit must be a positive int")
    rows = conn.execute(
        "SELECT id, name FROM users ORDER BY created_at, id LIMIT ?", (limit,)
    ).fetchall()
    return [(str(r[0]), str(r[1])) for r in rows]
```

---

## 适用边界与例外

1. 小字典表全量加载进内存可接受，写明规模上界。
2. 一次性数据修复脚本可全表扫描，但须限速并避开高峰。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具数不出运行时到底发了多少条查询，执行计划在真实数据分布下走不走索引也看不出来。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_dbt_003_batched_fetch`：批量取数结果正确且空列表直接返回空 dict，反例逐条查也能查对、差别在往返次数。

---

## 权威来源

- [Python Standard Library — sqlite3](https://docs.python.org/3/library/sqlite3.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
