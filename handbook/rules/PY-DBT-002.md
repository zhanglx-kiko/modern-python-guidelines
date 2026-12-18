# PY-DBT-002 关系型数据库约束与重复提交幂等必须由数据库唯一与外键约束兜底，SQLite 外键须在无活动事务时开启并读回确认

## 规则元数据

```toml
id = "PY-DBT-002"
title_zh = "关系型数据库约束与重复提交幂等必须由数据库唯一与外键约束兜底，SQLite 外键须在无活动事务时开启并读回确认"
title_en = "Enforce Uniqueness and Idempotency via Database Constraints and Verify SQLite `PRAGMA foreign_keys` Outside Active Transactions"
level = "mandatory"
level_zh = "强制"
chapter_number = 16
chapter_zh = "第16章 数据库、事务与缓存一致性"
chapter_en = "Chapter 16 · Databases, Transactions, and Cache Consistency"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下依赖关系型数据库维护唯一性、外键参照完整性与重复提交幂等裁决的持久化层。"
applicability_en = "Applies across Python 3.11–3.15 to relational database persistence enforcing uniqueness, foreign keys, and idempotent write submission."
summary_en = "Rely on database `PRIMARY KEY`/`UNIQUE` and foreign-key constraints rather than racy pre-SELECTs; for SQLite, execute `PRAGMA foreign_keys = ON` ONLY while `in_transaction` is `False` (before switching `autocommit=False` on Python 3.12+) and read back `1` to confirm enforcement."
verified_date = "2026-12-17"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "Ruff 与 mypy 无法检测 `PRAGMA foreign_keys = ON` 是否在活动事务内静默失效，也无法验证数据库唯一约束和同键异参冲突是否按协议拒绝。",
  "SQLite 样板验证仅证明 SQLite 行为，不能外推为 PostgreSQL 或 MySQL 的锁与隔离保证。",
]
not_covered_en = [
  "Neither Ruff nor mypy detects silent no-op `PRAGMA foreign_keys = ON` inside active SQLite transactions or verifies database-enforced idempotency conflicts.",
  "SQLite behavioral tests prove SQLite semantics only and must not be extrapolated to PostgreSQL or MySQL.",
]

[[examples.compliant]]
path = "examples/patterns/sqlite_transactions.py"
symbol = "open_sqlite_foreign_keys_verified"
description_zh = "在无活动事务状态下执行 `PRAGMA foreign_keys = ON` 并读回验证等于 `1`（兼容 Python 3.11–3.15；同文件另提供 3.12+ 的 `open_sqlite_pep249_with_foreign_keys`）。"
description_en = "Enables `PRAGMA foreign_keys = ON` outside any active transaction and reads back `1` (3.11–3.15 compatible; sibling helper covers 3.12+ PEP 249 order)."

[[examples.compliant]]
path = "examples/patterns/sqlite_transactions.py"
symbol = "submit_order_idempotent_sqlite"
description_zh = "依赖数据库主键约束裁决重复提交：同键同参幂等返回既有结果，同键异参抛出 `IdempotencyConflictError` 且不改写原数据。"
description_en = "Enforces idempotency via DB PRIMARY KEY: identical replays return persisted state while payload mismatches raise `IdempotencyConflictError`."

[[examples.violations]]
path = "fixtures/counterexamples/stage2_rule_gaps.py"
symbol = "enable_sqlite_fk_inside_active_tx_bug"
description_zh = "在事务外显式关闭外键，进入事务后才执行 `PRAGMA foreign_keys = ON`，导致 SQLite 静默忽略并放行孤儿子行写入。"
description_en = "Explicitly starts with foreign keys OFF and attempts to enable them inside BEGIN, leaving foreign keys disabled (`0`) and allowing orphan child inserts."

[[tests]]
path = "tests/test_rule_py_dbt_001.py"
symbol = "test_a1_sqlite_foreign_key_ordering_and_enforcement"
description_zh = "验证无活动事务开启外键并读回 1、拒绝孤儿子行（`SQLITE_CONSTRAINT_FOREIGNKEY`）、3.12+ 正确顺序及连接显式关闭证明。"

[[tests]]
path = "tests/test_rule_py_dbt_001.py"
symbol = "test_a1_counterexample_pragma_foreign_keys_inside_active_tx_is_ignored"
description_zh = "从显式 OFF 开始，复现活动事务内执行 `PRAGMA foreign_keys = ON` 静默失效（读回 0）且孤儿子行被写入的反例。"

[[tests]]
path = "tests/test_rule_py_dbt_001.py"
symbol = "test_py_dbt_002_idempotent_submission_same_vs_conflicting_payload"
description_zh = "验证数据库主键兜底下的同键同参幂等重放与同键异参冲突拒绝。"

[[tests]]
path = "tests/test_rule_py_dbt_001.py"
symbol = "test_fk_enabled_cannot_be_disabled_inside_transaction"
description_zh = "事务外先启用外键，事务内关闭无效，孤儿行被拒。"

[[sources]]
title = "SQLite Documentation — PRAGMA foreign_keys & Foreign Key Support"
url = "https://www.sqlite.org/pragma.html#pragma_foreign_keys"
kind = "tool-docs"
verified_date = "2026-12-17"
note_zh = "SQLite 官方明确规定 `PRAGMA foreign_keys` 在事务内执行无效果，且不能假设所有 SQLite 构建默认值相同。"

[[sources]]
title = "Python 3.15 Standard Library — sqlite3 Transaction Control via `autocommit`"
url = "https://docs.python.org/3.15/library/sqlite3.html#transaction-control-via-the-autocommit-attribute"
kind = "python-stdlib-docs"
verified_date = "2026-12-17"
note_zh = "官方说明 Python 3.12+ 以 `autocommit=False` 建连即打开事务（`in_transaction == True`），开启外键须先于该事务完成。"
```

---

## 规则正文

**【强制】** 业务唯一性、参照完整性与重复提交幂等必须由数据库 `PRIMARY KEY` / `UNIQUE` 与外键约束兜底（不可仅靠应用层先 `SELECT` 再 `INSERT`）；当重复提交命中既有幂等键时，**必须**比对核心业务载荷，同键同参返回原结果，同键异参显式拒绝并保持原记录不变。

使用标准库 `sqlite3` 时，**必须**遵守以下外键初始化纪律：

1. 不依赖不同平台 SQLite 构建的默认外键开关状态；
2. 仅在 `conn.in_transaction == False`（无活动事务）时执行 `PRAGMA foreign_keys = ON`，并立即读回 `PRAGMA foreign_keys` 确认值为 `1`；
3. 在仅面向 Python `3.12+` 并选用 PEP 249 `autocommit=False` 的代码中，**必须**先以 `autocommit=True` 建连、执行并读回 `PRAGMA foreign_keys == 1` 后，再切换 `conn.autocommit = False`（Python `3.11` 不得传入不支持的 `autocommit` 参数）。

---

## 设计理由

1. **事务内的 PRAGMA 保持原值**。在事务外分别设置并读回 `OFF` 和 `ON`，再 `BEGIN` 后尝试切换到相反值。前者仍允许孤儿行，后者仍拒绝。外键默认值取决于构建。
2. **仅检查 PRAGMA 不抛错不够**：必须读回确认等于 `1`，并在测试中实际断言非法孤儿子行触发 `SQLITE_CONSTRAINT_FOREIGNKEY`。
3. **防并发重复写与同键异参篡改**：数据库唯一索引保证高并发下至多一条成功，应用层捕获 `IntegrityError` 后校验载荷一致性即可严格实现幂等语义。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage2_rule_gaps.py`](../../fixtures/counterexamples/stage2_rule_gaps.py)（函数 `enable_sqlite_fk_inside_active_tx_bug`）。在事务外显式关闭并读回后，在活动事务内执行 `PRAGMA foreign_keys = ON`，读回 `fk_state == 0` 且成功插入无父记录的孤儿明细。

<!-- sync-code: fixtures/counterexamples/stage2_rule_gaps.py#enable_sqlite_fk_inside_active_tx_bug -->
```python
def enable_sqlite_fk_inside_active_tx_bug(db_path: Path) -> tuple[bool, int]:
    """Counterexample for PY-DBT-002: executes ``PRAGMA foreign_keys = ON`` in active tx.

    Explicitly start with enforcement OFF outside a transaction. Inside BEGIN
    the PRAGMA cannot change it, regardless of the SQLite build default.
    """
    with closing(sqlite3.connect(db_path, isolation_level=None)) as conn:
        conn.execute("PRAGMA foreign_keys = OFF")
        if conn.execute("PRAGMA foreign_keys").fetchone() != (0,):
            raise RuntimeError("expected foreign keys OFF before BEGIN")
        conn.execute("BEGIN")
        in_tx = conn.in_transaction
        conn.execute("PRAGMA foreign_keys = ON")
        row = conn.execute("PRAGMA foreign_keys").fetchone()
        fk_state = int(row[0]) if row is not None else -1
        conn.execute(
            "INSERT INTO order_lines (order_no, sku, boxes) VALUES (?, ?, ?)",
            ("NON-EXISTENT-PARENT", "ORPHAN-SKU", 1),
        )
        conn.execute("COMMIT")
        return in_tx, fk_state
```

---

## 合规正例

源码位置：[`examples/patterns/sqlite_transactions.py`](../../examples/patterns/sqlite_transactions.py)（函数 `open_sqlite_foreign_keys_verified` 与 `submit_order_idempotent_sqlite`；Python 3.12+ 专用顺序见同文件 `open_sqlite_pep249_with_foreign_keys`）：

<!-- sync-code: examples/patterns/sqlite_transactions.py#open_sqlite_foreign_keys_verified -->
```python
def open_sqlite_foreign_keys_verified(db_path: Path) -> sqlite3.Connection:
    """Open an explicit-transaction SQLite connection and verify foreign keys are active.

    Ref: PY-DBT-002. Executes ``PRAGMA foreign_keys = ON`` while ``in_transaction``
    is ``False`` (SQLite ignores ``PRAGMA foreign_keys`` inside an active
    transaction) and reads back the PRAGMA value to confirm it equals ``1``.
    Compatible across Python 3.11–3.15.
    """
    conn = sqlite3.connect(db_path, isolation_level=None)
    try:
        if conn.in_transaction:
            raise RuntimeError(
                "expected no active transaction before PRAGMA foreign_keys"
            )
        conn.execute("PRAGMA foreign_keys = ON")
        row = conn.execute("PRAGMA foreign_keys").fetchone()
        if row is None or int(row[0]) != 1:
            raise RuntimeError("SQLite failed to enable PRAGMA foreign_keys")
    except BaseException:
        conn.close()
        raise
    return conn
```

<!-- sync-code: examples/patterns/sqlite_transactions.py#submit_order_idempotent_sqlite -->
```python
def submit_order_idempotent_sqlite(
    db_path: Path,
    order_no: str,
    created_by: str,
    lines: Sequence[OrderLineInput],
) -> IdempotentOrderResult:
    """Persist an order idempotently using database PRIMARY KEY & foreign-key guarantees.

    Ref: PY-DBT-002. Relies on SQLite's ``PRIMARY KEY`` constraint (not a racy
    pre-SELECT) to enforce uniqueness:
    - First submission inserts header + lines atomically and returns ``created=True``.
    - Re-submission with identical key and payload returns the persisted snapshot
      with ``created=False``.
    - Re-submission with the same key but a different ``created_by`` or line items
      raises ``IdempotencyConflictError`` without mutating stored rows.
    """
    expected_lines = tuple((item.sku, item.boxes) for item in lines)
    try:
        save_replenishment_order_atomic(db_path, order_no, created_by, lines)
    except sqlite3.IntegrityError as exc:
        if exc.sqlite_errorname != "SQLITE_CONSTRAINT_PRIMARYKEY":
            raise
        existing_by, existing_lines = read_persisted_order_detail(db_path, order_no)
        if existing_by == created_by and tuple(existing_lines) == expected_lines:
            return IdempotentOrderResult(
                order_no=order_no,
                created=False,
                created_by=existing_by,
                lines=tuple(existing_lines),
            )
        raise IdempotencyConflictError(
            f"order_no {order_no!r} already exists with a different payload"
        ) from exc

    return IdempotentOrderResult(
        order_no=order_no,
        created=True,
        created_by=created_by,
        lines=expected_lines,
    )
```

---

## 适用边界与例外

1. **禁止将 SQLite 行为外推至 PostgreSQL / MySQL**：本规则的 `PRAGMA foreign_keys` 初始化顺序专属于 SQLite；PostgreSQL、MySQL（InnoDB）等生产数据库需在对应目标库上独立验证外键、隔离级别与唯一索引并发冲突语义。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。

---

## 对应自动化测试

- [`test_fk_enabled_cannot_be_disabled_inside_transaction`](../../tests/test_rule_py_dbt_001.py) 验证事务外先启用外键，事务内关闭无效，孤儿行被拒。

- [`tests/test_rule_py_dbt_001.py`](../../tests/test_rule_py_dbt_001.py)（`test_a1_sqlite_foreign_key_ordering_and_enforcement`、`test_a1_counterexample_pragma_foreign_keys_inside_active_tx_is_ignored`、`test_py_dbt_002_idempotent_submission_same_vs_conflicting_payload`）。

---

## 权威来源

- [SQLite Documentation — PRAGMA foreign_keys](https://www.sqlite.org/pragma.html#pragma_foreign_keys)（`tool-docs`，核验日期：`2026-12-17`）
- [SQLite Documentation — Foreign Key Support](https://www.sqlite.org/foreignkeys.html)（`tool-docs`，核验日期：`2026-12-17`）
- [Python 3.15 Standard Library — sqlite3 Transaction Control via `autocommit`](https://docs.python.org/3.15/library/sqlite3.html#transaction-control-via-the-autocommit-attribute)（`python-stdlib-docs`，核验日期：`2026-12-17`）
