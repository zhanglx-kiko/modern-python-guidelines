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
summary_en = "Validate one immutable request snapshot before writing. Validate the original order number, creator, SKUs and counts on input and readback. Compare text exactly and preserve line order. Reject invalid data and conflicting replays without mutation. Rely on database `PRIMARY KEY`/`UNIQUE` and foreign-key constraints rather than racy pre-SELECTs; for SQLite, execute `PRAGMA foreign_keys = ON` ONLY while `in_transaction` is `False` (before switching `autocommit=False` on Python 3.12+) and read back `1` to confirm enforcement."
verified_date = "2026-12-18"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "Ruff 与 mypy 无法检测 `PRAGMA foreign_keys = ON` 是否在活动事务内静默失效，也无法验证数据库唯一约束和同键异参冲突是否按协议拒绝。",
  "静态类型检查无法证明实际文本或箱数的存储类别或读回是否无损。SQLite 样板验证仅证明 SQLite 行为，不能外推为 PostgreSQL 或 MySQL 的锁与隔离保证。",
]
not_covered_en = [
  "Neither Ruff nor mypy detects silent no-op `PRAGMA foreign_keys = ON` inside active SQLite transactions or verifies database-enforced idempotency conflicts.",
  "Static checks cannot establish storage classes or lossless readback. SQLite behavioral tests prove SQLite semantics only and must not be extrapolated to PostgreSQL or MySQL.",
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

[[examples.compliant]]
path = "examples/patterns/sqlite_transactions.py"
symbol = "read_persisted_order_detail"
description_zh = "读回时核对两表订单号，校验创建人、SKU 和箱数的原值，拒绝将字节串转成文本或将 REAL 1.5 截成整数 1。"
description_en = "Check both stored keys and validate the raw creator, SKUs and counts. Never stringify bytes or truncate a REAL count."

[[examples.compliant]]
path = "examples/patterns/sqlite_transactions.py"
symbol = "_order_text"
description_zh = "订单号与创建人只校验非空白和 Unicode 有效性，保留原文。"
description_en = "Validate nonblank Unicode order numbers and creators without rewriting their spelling."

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

[[tests]]
path = "tests/test_order_workflow.py"
symbol = "test_persist_and_compare_one_payload_snapshot"
description_zh = "即使输入在两次遍历间改变，落库内容与回执仍须一致。"

[[tests]]
path = "tests/test_order_workflow.py"
symbol = "test_invalid_boxes_cannot_create_or_replay_an_order"
description_zh = "非法箱数既不能创建订单，也不能重放已有的 1 箱订单。"

[[tests]]
path = "tests/test_order_workflow.py"
symbol = "test_invalid_stored_boxes_block_readback_and_replay"
description_zh = "在独立建表的临时库中注入异常值，两处读回与幂等提交均拒绝，直查数量和存储类别保持原样。"

[[tests]]
path = "tests/test_order_workflow.py"
symbol = "test_concurrent_order_replay_requires_same_creator_and_ordered_lines"
description_zh = "同键并发提交只创建一单，换人、改量和换序均被拒绝。"

[[tests]]
path = "tests/test_order_workflow.py"
symbol = "test_order_submission_never_adopts_orphan_lines"
description_zh = "仅有孤儿明细时拒绝补写主表或追加新明细。"

[[tests]]
path = "tests/test_order_workflow.py"
symbol = "test_invalid_order_text_cannot_create_or_replay"
description_zh = "直接写入和幂等提交均拒绝非法订单号、创建人或 SKU，查询也拒绝非法订单号。"

[[tests]]
path = "tests/test_order_workflow.py"
symbol = "test_invalid_stored_text_blocks_both_readers_and_replay"
description_zh = "两处读取及重放均拒绝字节串、整数、空白或空值，独立查询确认原单不变。"

[[tests]]
path = "tests/test_order_workflow.py"
symbol = "test_sql_equality_does_not_validate_stored_order_numbers"
description_zh = "即使 SQL 匹配到整数订单号，也要拒绝主表或明细的非文本键。"

[[tests]]
path = "tests/test_order_workflow.py"
symbol = "test_real_text_round_trips_without_normalization"
description_zh = "合法数字文本、形似字节串的文本及带空格的中文和扩展字符原样写入、读取和重放。"

[[sources]]
title = "SQLite — Datatypes In SQLite, Type Affinity"
url = "https://www.sqlite.org/datatype3.html#type_affinity"
kind = "tool-docs"
verified_date = "2026-12-18"
note_zh = "普通表的 TEXT 列可以存储 BLOB，也可能把数字转成文本。INTEGER 列可能存储 REAL。"

[[sources]]
title = "Python 3.11 — sqlite3, SQLite and Python types"
url = "https://docs.python.org/3.11/library/sqlite3.html#sqlite-and-python-types"
kind = "python-stdlib-docs"
verified_date = "2026-12-18"
note_zh = "默认读回时，TEXT 对应 str，BLOB 对应 bytes，INTEGER 对应 int，REAL 对应 float。"

[[sources]]
title = "Python 3.14 — sqlite3, SQLite and Python types"
url = "https://docs.python.org/3.14/library/sqlite3.html#sqlite-and-python-types"
kind = "python-stdlib-docs"
verified_date = "2026-12-18"
note_zh = "默认读回时，TEXT 对应 str，BLOB 对应 bytes，INTEGER 对应 int，REAL 对应 float。"

[[sources]]
title = "Python 3.15 — sqlite3, SQLite and Python types"
url = "https://docs.python.org/3.15/library/sqlite3.html#sqlite-and-python-types"
kind = "python-stdlib-docs"
verified_date = "2026-12-18"
note_zh = "默认读回时，TEXT 对应 str，BLOB 对应 bytes，INTEGER 对应 int，REAL 对应 float。"

[[sources]]
title = "Python 3.11 — Text Sequence Type, str"
url = "https://docs.python.org/3.11/library/stdtypes.html#str"
kind = "python-stdlib-docs"
verified_date = "2026-12-18"
note_zh = "调用 str(bytes_value) 且未指定编码或错误处理方式时，得到字节串的可打印表示。"

[[sources]]
title = "Python 3.14 — Text Sequence Type, str"
url = "https://docs.python.org/3.14/builtins/stdtypes.html#str"
kind = "python-stdlib-docs"
verified_date = "2026-12-18"
note_zh = "调用 str(bytes_value) 且未指定编码或错误处理方式时，得到字节串的可打印表示。"

[[sources]]
title = "Python 3.15 — Text Sequence Type, str"
url = "https://docs.python.org/3.15/builtins/stdtypes.html#str"
kind = "python-stdlib-docs"
verified_date = "2026-12-18"
note_zh = "调用 str(bytes_value) 且未指定编码或错误处理方式时，得到字节串的可打印表示。"

[[sources]]
title = "凌霄版补货单 SKU 和箱数契约"
ref = "handbook/rules/PY-VAL-001.md"
kind = "lingxiao-decision"
verified_date = "2026-12-18"
note_zh = "提交和读回均复用补货单样板的 SKU 文本校验和箱数限制。"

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
[agent]
priority = 1
trigger_terms = ["PY-DBT-002", "关系型数据库约束与重复提交幂等必须由数据库唯一与外键约束兜底，SQLite 外键须在无活动事务时开启并读回确认", "第16章 数据库、事务与缓存一致性", "幂等键", "重复提交", "唯一约束", "外键约束", "SQLite 外键", "同键异参", "重复下单", "点两次提交两遍", "幂等防重", "PRAGMA foreign_keys", "foreign_keys=ON", "IntegrityError", "duplicate submission"]
preflight_zh = ["确定幂等键作用域、同键异参处理和数据库约束归属。", "确认 SQLite 或目标数据库约束在实际连接生命周期中已启用。"]
required_evidence_zh = ["运行隔离验证，重复提交同键同参、同键异参和外键非法数据，并核对独立连接状态。", "读取实际约束状态和错误分类，验证重试不会重复副作用。"]
stop_conditions_zh = ["数据库无法兜底唯一性、外键或幂等性时停止。", "仅在内存锁或单进程测试中通过时不得宣称持久化安全。"]
human_decision_zh = ["需要改变 schema、幂等键语义或重复请求响应时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 业务唯一性、参照完整性与重复提交幂等必须由数据库 `PRIMARY KEY` / `UNIQUE` 与外键约束兜底（不可仅靠应用层先 `SELECT` 再 `INSERT`）；当重复提交命中既有幂等键时，**必须**比对核心业务载荷，同键同参返回原结果，同键异参显式拒绝并保持原记录不变。

写入前必须校验请求，写入和重放比对使用同一份不可变快照。读回的核心字段也要按契约校验。任一侧数据不合规时，拒绝请求并保留原记录，禁止通过有损转换判定相等或在重放时补写明细。

使用标准库 `sqlite3` 时，**必须**遵守以下外键初始化纪律：

1. 不依赖不同平台 SQLite 构建的默认外键开关状态；
2. 仅在 `conn.in_transaction == False`（无活动事务）时执行 `PRAGMA foreign_keys = ON`，并立即读回 `PRAGMA foreign_keys` 确认值为 `1`；
3. 在仅面向 Python `3.12+` 并选用 PEP 249 `autocommit=False` 的代码中，**必须**先以 `autocommit=True` 建连、执行并读回 `PRAGMA foreign_keys == 1` 后，再切换 `conn.autocommit = False`（Python `3.11` 不得传入不支持的 `autocommit` 参数）。

---

## 设计理由

1. **事务内的 PRAGMA 保持原值**。在事务外分别设置并读回 `OFF` 和 `ON`，再 `BEGIN` 后尝试切换到相反值。前者仍允许孤儿行，后者仍拒绝。外键默认值取决于构建。
2. **仅检查 PRAGMA 不抛错不够**：必须读回确认等于 `1`，并在测试中实际断言非法孤儿子行触发 `SQLITE_CONSTRAINT_FOREIGNKEY`。
3. **唯一约束只能裁决键是否重复**。样板只在订单号主键冲突时读回原单，按原始订单号、创建人和有序的 SKU、箱数逐项比较。其他约束错误原样抛出。
4. **相等比较可能掩盖错误**。Python 中 `True == 1`，普通 SQLite 表的 `INTEGER` 列也能存入 `REAL 1.5`。默认驱动会把后者读成 `float`。若先调用 `int(1.5)`，提交 1 箱就会错误地拿到原单回执。
5. **字节串的显示形式可以与合法文本重名**。普通 SQLite 表的 `TEXT` 列可以存下 BLOB。默认驱动将其读为 `bytes`，例如 `b"A"`。调用 `str(b"A")` 会得到文本 `"b'A'"`，恰好也可以是真实的 SKU。对创建人做同样的转换还会误认提交人。遇到字节串应拒绝，真正的文本 `"b'A'"` 和 `"b'buyer'"` 则按原文比较。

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

订单号和创建人按原文校验。明细只从输入序列读取一次，写入、回执和冲突比对共用这份快照。事务实现见 [PY-DBT-001](./PY-DBT-001.md)。

<!-- sync-code: examples/patterns/sqlite_transactions.py#_order_text -->
```python
def _order_text(value: object, field: str) -> str:
    """Require nonblank Unicode without changing the caller's spelling."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be nonblank text")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{field} must be valid Unicode") from exc
    return value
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
    order_no = _order_text(order_no, "order_no")
    created_by = _order_text(created_by, "created_by")
    expected_lines = tuple(
        (validate_sku(item.sku), validate_boxes(item.boxes)) for item in lines
    )
    try:
        _insert_order(db_path, order_no, created_by, expected_lines)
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

两处查询都先校验订单号。SQL 的相等判断可能受列的类型亲和性影响，读回时还要逐项核对主表和明细中的键。SKU 和箱数分别交给 [`validate_sku` 和 `validate_boxes`](../../examples/replenishment/importer.py)。

<!-- sync-code: examples/patterns/sqlite_transactions.py#read_persisted_order_detail -->
```python
def read_persisted_order_detail(
    db_path: Path,
    order_no: str,
) -> tuple[str | None, list[tuple[str, int]]]:
    """Read the original values through an independent connection, without coercion."""
    order_no = _order_text(order_no, "order_no")
    with closing(open_sqlite_foreign_keys_verified(db_path)) as conn:
        header = conn.execute(
            "SELECT order_no, created_by FROM orders WHERE order_no = ?",
            (order_no,),
        ).fetchone()
        created_by = None
        if header is not None:
            if header[0] != order_no:
                raise ValueError("stored order_no does not match the requested text")
            created_by = _order_text(header[1], "created_by")

        persisted_lines = []
        rows = conn.execute(
            "SELECT order_no, sku, boxes FROM order_lines WHERE order_no = ? ORDER BY id",
            (order_no,),
        )
        for stored_key, sku, boxes in rows:
            if stored_key != order_no:
                raise ValueError(
                    "stored line order_no does not match the requested text"
                )
            persisted_lines.append((validate_sku(sku), validate_boxes(boxes)))
        return created_by, persisted_lines
```

---

## 适用边界与例外

本样板的订单号、创建人和 SKU 必须是非空、非纯空白、无代理项的 Unicode 文本。保留首尾空白、大小写和原始字符序列。箱数按 [PY-VAL-001](./PY-VAL-001.md) 接受 1 至 1,000,000 的内置整数。请求或匹配到的存量字段不合规时抛出 `ValueError`，合法载荷与原单不同才抛出 `IdempotencyConflictError`。

SQLite 可能把整数订单号 `19` 存成文本 `"19"`。单凭已存文本无法追溯提交时的类型，必须在绑定参数前校验。新表检查 `typeof(boxes)` 和范围，但 SQLite 可能在检查前把输入转成整数。已存为整数 1 的值无法反推出调用者是否传过 `True`，因此提交前仍要校验原值。建表语句也不会替既有表补上约束。若已有同单号明细却缺少主表，插入主表不会触发键冲突。样板在事务内发现这类残留就回滚，保留现场供核查。

1. **禁止将 SQLite 行为外推至 PostgreSQL / MySQL**：本规则的 `PRAGMA foreign_keys` 初始化顺序专属于 SQLite；PostgreSQL、MySQL（InnoDB）等生产数据库需在对应目标库上独立验证外键、隔离级别与唯一索引并发冲突语义。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。

---

## 对应自动化测试

- [`test_invalid_order_text_cannot_create_or_replay`](../../tests/test_order_workflow.py) 直接写入和幂等提交均拒绝非法订单号、创建人或 SKU，查询也拒绝非法订单号。
- [`test_invalid_stored_text_blocks_both_readers_and_replay`](../../tests/test_order_workflow.py) 两处读取及重放均拒绝字节串、整数、空白或空值，独立查询确认原单不变。
- [`test_sql_equality_does_not_validate_stored_order_numbers`](../../tests/test_order_workflow.py) 即使 SQL 匹配到整数订单号，也要拒绝主表或明细的非文本键。
- [`test_real_text_round_trips_without_normalization`](../../tests/test_order_workflow.py) 合法数字文本、形似字节串的文本及带空格的中文和扩展字符原样写入、读取和重放。

- [`test_order_submission_never_adopts_orphan_lines`](../../tests/test_order_workflow.py) 仅有孤儿明细时拒绝补写主表或追加新明细。
- [`test_invalid_boxes_cannot_create_or_replay_an_order`](../../tests/test_order_workflow.py) 非法箱数既不能创建订单，也不能重放已有的 1 箱订单。
- [`test_invalid_stored_boxes_block_readback_and_replay`](../../tests/test_order_workflow.py) 在独立建表的临时库中注入异常值，两处读回与幂等提交均拒绝，直查数量和存储类别保持原样。
- [`test_concurrent_order_replay_requires_same_creator_and_ordered_lines`](../../tests/test_order_workflow.py) 同键并发提交只创建一单，换人、改量和换序均被拒绝。

- [`test_persist_and_compare_one_payload_snapshot`](../../tests/test_order_workflow.py) 即使输入在两次遍历间改变，落库内容与回执仍须一致。

- [`test_fk_enabled_cannot_be_disabled_inside_transaction`](../../tests/test_rule_py_dbt_001.py) 验证事务外先启用外键，事务内关闭无效，孤儿行被拒。

- [`tests/test_rule_py_dbt_001.py`](../../tests/test_rule_py_dbt_001.py)（`test_a1_sqlite_foreign_key_ordering_and_enforcement`、`test_a1_counterexample_pragma_foreign_keys_inside_active_tx_is_ignored`、`test_py_dbt_002_idempotent_submission_same_vs_conflicting_payload`）。

---

## 权威来源

- [Python 3.11 — Text Sequence Type, str](https://docs.python.org/3.11/library/stdtypes.html#str)（`python-stdlib-docs`，2026-12-18 核验）
- [Python 3.14 — Text Sequence Type, str](https://docs.python.org/3.14/builtins/stdtypes.html#str)（`python-stdlib-docs`，2026-12-18 核验）
- [Python 3.15 — Text Sequence Type, str](https://docs.python.org/3.15/builtins/stdtypes.html#str)（`python-stdlib-docs`，2026-12-18 核验）
- [SQLite — Datatypes In SQLite, Type Affinity](https://www.sqlite.org/datatype3.html#type_affinity)（`tool-docs`，2026-12-18 核验）
- [Python 3.11 — sqlite3, SQLite and Python types](https://docs.python.org/3.11/library/sqlite3.html#sqlite-and-python-types)（`python-stdlib-docs`，2026-12-18 核验）
- [Python 3.14 — sqlite3, SQLite and Python types](https://docs.python.org/3.14/library/sqlite3.html#sqlite-and-python-types)（`python-stdlib-docs`，2026-12-18 核验）
- [Python 3.15 — sqlite3, SQLite and Python types](https://docs.python.org/3.15/library/sqlite3.html#sqlite-and-python-types)（`python-stdlib-docs`，2026-12-18 核验）
- [凌霄版补货单 SKU 和箱数契约](./PY-VAL-001.md)（`lingxiao-decision`，2026-12-18 核验）
- [SQLite Documentation — PRAGMA foreign_keys](https://www.sqlite.org/pragma.html#pragma_foreign_keys)（`tool-docs`，核验日期：`2026-12-17`）
- [SQLite Documentation — Foreign Key Support](https://www.sqlite.org/foreignkeys.html)（`tool-docs`，核验日期：`2026-12-17`）
- [Python 3.15 Standard Library — sqlite3 Transaction Control via `autocommit`](https://docs.python.org/3.15/library/sqlite3.html#transaction-control-via-the-autocommit-attribute)（`python-stdlib-docs`，核验日期：`2026-12-17`）
