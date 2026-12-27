# PY-DBT-001 多步数据库写入在事务中途失败时必须完整回滚并经独立连接核验持久化状态

## 规则元数据

```toml
id = "PY-DBT-001"
title_zh = "多步数据库写入在事务中途失败时必须完整回滚并经独立连接核验持久化状态"
title_en = "Ensure Multi-Step Database Writes Roll Back Completely on Failure and Verify Final Persisted State"
level = "mandatory"
level_zh = "强制"
chapter_number = 16
chapter_zh = "第16章 数据库、事务与缓存一致性"
chapter_en = "Chapter 16 · Databases, Transactions, and Cache Consistency"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有包含多条关联写入（如主表与明细表）的关系型数据库持久化用例与事务集成测试。"
applicability_en = "Applies across Python 3.11–3.15 to relational database write operations spanning multiple dependent statements (such as order headers and line items) and their persistence tests."
summary_en = "Execute dependent multi-step database writes inside a single explicit atomic transaction that rolls back completely on any failure, always close connections deterministically (note that `with sqlite3.connect(...)` does NOT close the connection), and verify final persisted state via an independent connection."
verified_date = "2026-12-18"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "Ruff 与 mypy 无法判断多步 SQL 写入是否落在同一原子事务中、是否在失败路径正确执行 ROLLBACK，也无法发现 `with sqlite3.connect(...)` 遗漏关闭连接的问题。",
  "隔离临时 SQLite 测试仅证明当前事务编排逻辑在 SQLite 下的持久化原子性，不能替代 PostgreSQL / MySQL 生产数据库上的并发锁、隔离级别与外键/迁移集成验证。",
]
not_covered_en = [
  "Neither Ruff nor mypy can verify whether dependent SQL writes share a single atomic transaction, roll back cleanly on failure, or properly close `sqlite3.Connection` handles.",
  "Isolated SQLite tests prove local transaction orchestration on SQLite only and must not be extrapolated as concurrency or isolation-level guarantees for PostgreSQL or MySQL.",
]

[[examples.compliant]]
path = "examples/patterns/sqlite_transactions.py"
symbol = "save_replenishment_order_atomic"
description_zh = "以 `contextlib.closing` 确保连接释放，在显式 `BEGIN IMMEDIATE` / `COMMIT` / `ROLLBACK` 原子事务内写入订单主记录与全部明细，任一步失败即整笔回滚。"
description_en = "Uses `contextlib.closing` for deterministic closing and explicit `BEGIN IMMEDIATE` / `COMMIT` / `ROLLBACK` across order header and all line items, rolling back completely on any error."

[[examples.compliant]]
path = "examples/patterns/sqlite_transactions.py"
symbol = "read_persisted_order_snapshot"
sync_in_doc = false
description_zh = "通过独立连接读取主表与全部明细，拒绝异常文本或不合规箱数，保留无主表记录的明细供核查。"
description_en = "Reads both tables independently of the writer, rejecting invalid text or box counts and retaining orphan lines for inspection."

[[examples.compliant]]
path = "examples/patterns/sqlite_transactions.py"
symbol = "reserve_inventory"
description_zh = "按条件扣减，库存不足时回滚整笔预占。"
description_en = "Roll back the entire reservation on a shortage."

[[examples.compliant]]
path = "examples/patterns/sqlite_transactions.py"
symbol = "_insert_order"
description_zh = "直接写入与幂等提交共用同一段事务逻辑，逐行绑定快照中的原值。"
description_en = "Both write paths bind the frozen values in a single transaction."

[[examples.violations]]
path = "fixtures/counterexamples/stage2_rule_gaps.py"
symbol = "save_replenishment_order_partial_commit"
description_zh = "写入订单主表后立即提交，随后逐条提交明细；当第二条明细违反 `CHECK (boxes > 0)` 时，数据库永久残留半完成孤儿订单与第一条明细。"
description_en = "Commits after inserting the header and each line item, leaving an orphaned order header and first line persisted when the second line violates `CHECK (boxes > 0)`."

[[tests]]
path = "tests/test_rule_py_dbt_001.py"
symbol = "test_compliant_atomic_order_commit_persists_header_and_all_lines"
description_zh = "验证正常事务提交后，独立连接能读到完整订单主表与全部明细。"

[[tests]]
path = "tests/test_rule_py_dbt_001.py"
symbol = "test_compliant_atomic_order_rolls_back_completely_when_second_line_fails"
description_zh = "验证第二条明细失败后整笔事务回滚，独立连接读到 0 行残留，且资源释放后相同订单号可重新正常写入。"

[[tests]]
path = "tests/test_rule_py_dbt_001.py"
symbol = "test_counterexample_partial_commit_leaves_corrupt_orphan_rows"
description_zh = "对比验证提前分步提交的反例在失败后向磁盘残留孤儿主记录与部分明细。"

[[tests]]
path = "tests/test_rule_py_dbt_001.py"
symbol = "test_a4_primary_key_conflict_rolls_back_and_preserves_existing_order"
description_zh = "验证真实主键冲突场景回滚后，独立连接核对原订单头与原明细均未被修改或插入重复行。"

[[tests]]
path = "tests/test_order_workflow.py"
symbol = "test_stock_race_and_multi_line_rollback"
description_zh = "两个独立连接争抢相同库存，第二行失败时回滚已扣库存和预占记录。"

[[tests]]
path = "tests/test_rule_py_dbt_001.py"
symbol = "test_atomic_writer_rejects_invalid_input"
description_zh = "直接写入时拒绝非严格整数和超上限箱数，独立连接确认主表与明细均为空。"

[[tests]]
path = "tests/test_rule_py_dbt_001.py"
symbol = "test_new_table_rejects_invalid_boxes_even_with_direct_sql"
description_zh = "绕过应用直接写入 1.5 箱或超上限整数，新表的 CHECK 仍拒绝明细。"

[[tests]]
path = "tests/test_order_workflow.py"
symbol = "test_invalid_order_text_cannot_create_or_replay"
description_zh = "直接写入和幂等提交均拒绝非法订单号、创建人或 SKU，查询也拒绝非法订单号。"

[[tests]]
path = "tests/test_rule_py_dbt_001.py"
symbol = "test_atomic_order_preserves_unicode_and_bytes_like_text"
description_zh = "直接写入合法 Unicode 和形似字节串的文本，重放后独立核对主表和有序明细的原值与存储类别。"

[[sources]]
title = "凌霄版工程约定"
ref = "tests/test_order_workflow.py"
kind = "lingxiao-decision"
verified_date = "2026-12-18"
note_zh = "整笔预占失败时所有已扣数量和请求记录都要回滚。"

[[sources]]
title = "Python 3.15 Standard Library — sqlite3 (Controlling Transactions & Connection Context Manager)"
url = "https://docs.python.org/3.15/library/sqlite3.html#transaction-control-via-the-autocommit-attribute"
kind = "python-stdlib-docs"
verified_date = "2026-12-17"
note_zh = "官方明确说明 `with conn:` 仅管理提交/回滚而不关闭连接，且 Python 3.12+ 以 `autocommit=False` 建连后会立即进入活动事务，修改 `PRAGMA foreign_keys` 必须在无活动事务时执行。"

[[sources]]
title = "SQLite Documentation — PRAGMA foreign_keys"
url = "https://www.sqlite.org/pragma.html#pragma_foreign_keys"
kind = "tool-docs"
verified_date = "2026-12-17"
note_zh = "SQLite 官方明确指出在事务内部执行 `PRAGMA foreign_keys` 无效，且不能假设不同构建的默认开启状态一致。"

[[sources]]
title = "Python 3.11 Standard Library — sqlite3"
url = "https://docs.python.org/3.11/library/sqlite3.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "确认 Python 3.11 通过 `isolation_level=None` 配合显式 `BEGIN`/`COMMIT`/`ROLLBACK` 可获得跨 3.11–3.15 一致的显式事务语义。"

[[sources]]
title = "PEP 249 — Python Database API Specification v2.0"
url = "https://peps.python.org/pep-0249/"
kind = "pep"
verified_date = "2026-12-16"
note_zh = "Python 关系型数据库驱动的标准事务接口契约（`commit` / `rollback` / `close`）。"

[[sources]]
title = "Lingxiao Edition Engineering Decision — Independent Connection Persistence Verification"
ref = "examples/patterns/sqlite_transactions.py"
kind = "lingxiao-decision"
verified_date = "2026-12-16"
note_zh = "凌霄版工程决策：事务提交与回滚测试必须使用独立连接读取最终落盘状态，且明确区分本地 SQLite 样板验证与生产数据库差异。"
[agent]
priority = 1
trigger_terms = ["第16章 数据库、事务与缓存一致性", "PY-DBT-001", "多步数据库写入在事务中途失败时必须完整回滚并经独立连接核验持久化状态", "事务回滚", "部分写入", "数据库事务", "atomic transaction", "独立连接核对", "中途失败", "写一半失败", "事务没回滚", "一半写进去一半没", "rollback 没生效", "全部成功或全部失败", "要么全成要么全回滚", "partial commit"]
preflight_zh = ["列出事务边界、写入顺序、失败点和提交责任。", "写出成功、途中失败、重复执行和中断后的持久化预期。"]
required_evidence_zh = ["运行隔离验证，在每个关键写入点注入失败，并用独立连接核对提交或回滚状态。", "验证外部副作用与数据库事务的恢复、补偿和审计记录。"]
stop_conditions_zh = ["事务边界或外部副作用无法共同裁决时停止。", "只看调用返回值而未查独立持久化状态时不得宣称原子。"]
human_decision_zh = ["需要改变事务、补偿、迁移或恢复契约时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 当单个业务用例需要对关系型数据库执行多条存在一致性依赖的写入操作（例如写入订单主表与多条订单明细）时，**必须**将全部关联写入纳入同一个显式原子事务边界内，在任意步骤失败时完整执行回滚，并确保数据库连接在正常与异常路径下都确定释放。

同时必须遵守三项配套工程纪律：

1. **禁止在子步骤中提前零散 `commit()`**：事务的开启、提交与回滚由业务用例编排边界统一拥有；
2. **区分“结束事务”与“关闭连接”**：标准库 `sqlite3` 中 `with sqlite3.connect(...) as conn:` **只提交或回滚事务，不会关闭连接**，必须配合 `contextlib.closing(conn)` 或外层 `try...finally: conn.close()` 确保释放文件与连接资源；
3. **测试事务原子性必须用独立连接读盘验证**：验证正常提交与中途失败回滚时，应在事务结束并关闭写连接后，新开一条**独立连接**查询最终持久化状态，证明成功数据完整可见、失败回滚零半完成脏行。

---

## 设计理由

1. **防范半完成脏数据落盘**：如果先插入订单主记录并提交，再插入第二条明细时触发 `CHECK` 约束、外键约束或应用异常，数据库中就会永久留下一个明细缺失的孤儿订单，引发库存核算、报表统计与重试幂等连环故障。
2. **跨版本 `sqlite3` 事务模式差异（Python 3.11 vs 3.12+）**：Python `3.11` 仅支持 `isolation_level`，而 Python `3.12+`（含 `3.14` / `3.15`）新增了 PEP 249 语义的 `autocommit` 参数（默认仍为 `sqlite3.LEGACY_TRANSACTION_CONTROL`）。在兼容 `3.11–3.15` 的代码中采用 `isolation_level=None` + 显式 `BEGIN IMMEDIATE` / `COMMIT` / `ROLLBACK`，可以跨版本消除隐式 DML 事务差异并显式掌控异常回滚。
3. **资源释放与 Windows 文件锁**：若异常路径漏关 `sqlite3.Connection`，不仅泄漏连接池/文件句柄，在 Windows 上还会锁住临时数据库文件导致清理失败或后续写入阻塞。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage2_rule_gaps.py`](../../fixtures/counterexamples/stage2_rule_gaps.py)（函数 `save_replenishment_order_partial_commit`）。先提交主表再逐条提交明细；当第二条明细 `boxes = 0` 违反数据库约束时，主表记录与第一条明细已经永久写入磁盘。

<!-- sync-code: fixtures/counterexamples/stage2_rule_gaps.py#save_replenishment_order_partial_commit -->
```python
def save_replenishment_order_partial_commit(
    db_path: Path,
    order_no: str,
    created_by: str,
    lines: Sequence[OrderLineInput],
) -> None:
    """Counterexample for PY-DBT-001: commits header and each line prematurely.

    When a later line fails a database ``CHECK`` constraint, earlier committed
    header and line rows remain persisted in SQLite as corrupt half-written state.
    """
    with closing(sqlite3.connect(db_path)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute(
            "INSERT INTO orders (order_no, created_by) VALUES (?, ?)",
            (order_no, created_by),
        )
        conn.commit()
        for item in lines:
            conn.execute(
                "INSERT INTO order_lines (order_no, sku, boxes) VALUES (?, ?, ?)",
                (order_no, item.sku, item.boxes),
            )
            conn.commit()
```

---

## 合规正例

源码位置：[`examples/patterns/sqlite_transactions.py`](../../examples/patterns/sqlite_transactions.py)。直接写入先按 [PY-DBT-002](./PY-DBT-002.md) 校验订单号和创建人，再用 [`validate_sku`](../../examples/replenishment/importer.py) 校验每行 SKU，按输入顺序冻结明细。两种写入入口共用 `_insert_order`，由它管理事务和连接关闭。

<!-- sync-code: examples/patterns/sqlite_transactions.py#save_replenishment_order_atomic -->
```python
def save_replenishment_order_atomic(
    db_path: Path,
    order_no: str,
    created_by: str,
    lines: Sequence[OrderLineInput],
) -> None:
    """Persist an order header and all line items in one atomic SQLite transaction.

    Ref: PY-DBT-001. Validate text before SQL binding. A nonpositive count
    still exercises the database CHECK and rollback in the direct write path.
    """
    order_no = _order_text(order_no, "order_no")
    created_by = _order_text(created_by, "created_by")
    frozen = tuple((validate_sku(item.sku), item.boxes) for item in lines)
    _insert_order(db_path, order_no, created_by, frozen)
```

<!-- sync-code: examples/patterns/sqlite_transactions.py#_insert_order -->
```python
def _insert_order(
    db_path: Path,
    order_no: str,
    created_by: str,
    lines: tuple[tuple[str, int], ...],
) -> None:
    """Write the caller's immutable snapshot and roll back on any failure."""
    with closing(open_sqlite_foreign_keys_verified(db_path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            conn.execute(
                "INSERT INTO orders (order_no, created_by) VALUES (?, ?)",
                (order_no, created_by),
            )
            # The new header must not silently adopt pre-existing orphan lines.
            if conn.execute(
                "SELECT 1 FROM order_lines WHERE order_no = ? LIMIT 1", (order_no,)
            ).fetchone():
                raise ValueError("orphan order lines already exist")
            for sku, boxes in lines:
                # SQLite may coerce inputs before CHECK. The table enforces boxes > 0.
                if type(boxes) is not int or boxes > MAX_BOXES_PER_RECORD:
                    raise ValueError("boxes must be a built-in int within the limit")
                conn.execute(
                    "INSERT INTO order_lines (order_no, sku, boxes) VALUES (?, ?, ?)",
                    (order_no, sku, boxes),
                )
            conn.execute("COMMIT")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
```

---

[`reserve_inventory`](../../examples/patterns/sqlite_transactions.py) 按条件扣减，库存不足时回滚整笔预占。 运行边界见[跨步骤测试](../../tests/test_order_workflow.py)。

<!-- sync-code: examples/patterns/sqlite_transactions.py#reserve_inventory -->
```python
def reserve_inventory(
    db_path: Path, request_id: str, lines: Sequence[OrderLineInput]
) -> None:
    """Reserve all lines or none, using a unique request in a single store.

    The store owns inventory(sku, available) and reservations(request_id).
    A duplicate key is a conflict. This example does not replay receipts.
    """
    frozen = tuple(lines)
    if not request_id.strip() or not frozen:
        raise ValueError("missing reservation key or lines")
    if any(type(item.boxes) is not int or item.boxes <= 0 for item in frozen):
        raise ValueError("expected positive box counts")
    with closing(open_sqlite_foreign_keys_verified(db_path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            conn.execute("INSERT INTO reservations VALUES (?)", (request_id,))
            for item in frozen:
                change = conn.execute(
                    "UPDATE inventory SET available = available - ? "
                    "WHERE sku = ? AND available >= ?",
                    (item.boxes, item.sku, item.boxes),
                )
                if change.rowcount != 1:
                    raise InsufficientStockError
            conn.execute("COMMIT")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
```

---

## 适用边界与例外

补货单的[幂等入口](./PY-DBT-002.md)在写入前校验整单。验证回滚时直接调用原子写入函数，让第二行的 0 箱触发数据库 `CHECK (boxes > 0)`。此时主表和第一行已经执行插入。核对错误码 `SQLITE_CONSTRAINT_CHECK`，再用独立连接直查两张表均为空，最后用同一单号重试。只测入口拒绝无法证明中途回滚。

1. **严禁将 SQLite 行为直接外推为其他数据库保证**：SQLite 采用库级单写锁且不同编译构建的外键默认状态不尽一致（需每连接在无活动事务时显式 `PRAGMA foreign_keys = ON` 并读回确认等于 `1`）；PostgreSQL、MySQL（InnoDB）等客户端-服务器数据库在 MVCC 隔离级别、行锁/间隙锁、DDL 隐式提交（如 MySQL DDL 会触发隐式提交）及连接池超时方面与 SQLite 存在本质差异。使用这些数据库的生产服务必须在目标同款数据库上额外执行集成验证。
2. **仅面向 Python 3.12+ 项目的 `sqlite3` 外键与 `autocommit=False` 初始化顺序**：如果项目最低版本已升至 `>=3.12` 并准备使用 PEP 249 事务模式，**不要**先用 `sqlite3.connect(db_path, autocommit=False)` 建连后再执行 `PRAGMA foreign_keys = ON`（此时连接已处于活动事务 `in_transaction == True`，SQLite 会静默忽略外键 PRAGMA，开关保持原值，可能为 `0` 或 `1`）。正确顺序是先在无活动事务状态下（例如 `autocommit=True`）执行 `PRAGMA foreign_keys = ON` 并读回验证等于 `1`，再切换 `conn.autocommit = False`（完整实现与回归测试见 [PY-DBT-002](./PY-DBT-002.md)）。
3. **跨独立批次或有意落盘审计回执的场景**：若业务契约明确要求记录一条“拒绝/审计回执”并在拒绝主操作的同时持久化该回执（或大批量导入按固定批次分段提交以便断点续传），应将每段原子边界设计为独立的显式事务，并保证重跑幂等，而不是把失败半成品留在主业务表中。

---

## 检查工具与覆盖边界

- **工具映射**：无完整自动化静态检查器替代（`coverage = "manual"`，`requires_human_review = true`）。
- **明确边界**：`save_replenishment_order_partial_commit` 可通过 Ruff 与严格 mypy 零告警，证明静态工具无法识别过早提交与回滚缺失，必须依靠隔离临时数据库上的真实回滚测试与独立连接核验。

---

## 对应自动化测试

- [`test_invalid_order_text_cannot_create_or_replay`](../../tests/test_order_workflow.py) 直接写入和幂等提交均拒绝非法订单号、创建人或 SKU，查询也拒绝非法订单号。
- [`test_atomic_order_preserves_unicode_and_bytes_like_text`](../../tests/test_rule_py_dbt_001.py) 直接写入合法 Unicode 和形似字节串的文本，重放后独立核对主表和有序明细的原值与存储类别。

- [`test_atomic_writer_rejects_invalid_input`](../../tests/test_rule_py_dbt_001.py) 直接写入时拒绝非严格整数和超上限箱数，独立连接确认主表与明细均为空。
- [`test_new_table_rejects_invalid_boxes_even_with_direct_sql`](../../tests/test_rule_py_dbt_001.py) 绕过应用直接写入 1.5 箱或超上限整数，新表的 CHECK 仍拒绝明细。

- [`test_stock_race_and_multi_line_rollback`](../../tests/test_order_workflow.py) 两个独立连接争抢相同库存，第二行失败时回滚已扣库存和预占记录。

- [`tests/test_rule_py_dbt_001.py`](../../tests/test_rule_py_dbt_001.py)：在隔离临时目录 SQLite 文件数据库上验证正常提交可见性、第二条明细约束失败后的完整回滚与独立连接零残留、真实主键冲突保持原单头与原明细不变、显式连接关闭证明与外键初始化顺序，以及反例残留孤儿行的对照行为。

---

## 权威来源

- [凌霄版工程约定](../../tests/test_order_workflow.py)（`lingxiao-decision`，2026-12-18 核验）。整笔预占失败时所有已扣数量和请求记录都要回滚。

- [Python 3.15 Standard Library — sqlite3 Transaction Control via `autocommit`](https://docs.python.org/3.15/library/sqlite3.html#transaction-control-via-the-autocommit-attribute)（`python-stdlib-docs`，核验日期：`2026-12-17`）
- [SQLite Documentation — PRAGMA foreign_keys](https://www.sqlite.org/pragma.html#pragma_foreign_keys)（`tool-docs`，核验日期：`2026-12-17`）
- [Python 3.11 Standard Library — sqlite3](https://docs.python.org/3.11/library/sqlite3.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [PEP 249 — Python Database API Specification v2.0](https://peps.python.org/pep-0249/)（`pep`，Final，核验日期：`2026-12-16`）
- 凌霄版独立连接持久化验收工程决策：[`examples/patterns/sqlite_transactions.py`](../../examples/patterns/sqlite_transactions.py)（`lingxiao-decision`，核验日期：`2026-12-16`）
