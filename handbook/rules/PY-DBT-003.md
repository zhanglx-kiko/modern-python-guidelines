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
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Batch related lookups with IN/joins, verify plans for hot queries, and paginate with a unique stable sort key."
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
symbol = "fetch_names_batched"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "fetch_names_n_plus_1_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_dbt_003_batched_fetch"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — sqlite3"
url = "https://docs.python.org/3/library/sqlite3.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 2
trigger_terms = ["PY-DBT-003", "查询应走索引并避免 N+1：批量取数、只查所需列、分页带稳定排序", "第16章 数据库、事务与缓存一致性", "N+1", "查询优化", "慢查询", "query plan", "循环里查数据库", "全表扫描", "SELECT *", "分页结果重复", "一条一条查数据库", "循环里查库", "explain 分析查询"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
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

---

## 适用边界与例外

1. 小字典表全量加载进内存可接受，写明规模上界。
2. 一次性数据修复脚本可全表扫描，但须限速并避开高峰。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_dbt_003_batched_fetch` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — sqlite3](https://docs.python.org/3/library/sqlite3.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
