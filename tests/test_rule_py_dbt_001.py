"""Behavioral tests for PY-DBT-001 (SQLite atomic rollback and independent readback)."""

from __future__ import annotations

import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pytest

from examples.patterns.sqlite_transactions import (
    IdempotencyConflictError,
    OrderLineInput,
    init_order_schema,
    open_sqlite_foreign_keys_verified,
    open_sqlite_pep249_with_foreign_keys,
    read_persisted_order_detail,
    read_persisted_order_snapshot,
    save_replenishment_order_atomic,
    submit_order_idempotent_sqlite,
)
from fixtures.counterexamples.stage2_rule_gaps import (
    enable_sqlite_fk_inside_active_tx_bug,
    save_replenishment_order_partial_commit,
)


def test_atomic_order_preserves_unicode_and_bytes_like_text(tmp_path: Path) -> None:
    db = tmp_path / "raw_text.db"
    init_order_schema(db)
    lines = [OrderLineInput("b'A'", 1), OrderLineInput(" 茶🍵 ", 2)]
    save_replenishment_order_atomic(db, "订单19", "b'buyer'", lines)
    receipt = submit_order_idempotent_sqlite(db, "订单19", "b'buyer'", lines)
    assert receipt.created is False
    assert receipt.lines == (("b'A'", 1), (" 茶🍵 ", 2))
    with closing(sqlite3.connect(db)) as check:
        assert check.execute(
            "SELECT order_no, typeof(order_no), created_by, typeof(created_by) FROM orders"
        ).fetchall() == [("订单19", "text", "b'buyer'", "text")]
        assert check.execute(
            "SELECT id, order_no, typeof(order_no), sku, typeof(sku), boxes, "
            "typeof(boxes) FROM order_lines ORDER BY id"
        ).fetchall() == [
            (1, "订单19", "text", "b'A'", "text", 1, "integer"),
            (2, "订单19", "text", " 茶🍵 ", "text", 2, "integer"),
        ]


def test_compliant_atomic_order_commit_persists_header_and_all_lines(
    tmp_path: Path,
) -> None:
    """Normal write commits atomically and is visible from an independent connection."""
    db_path = tmp_path / "orders_ok.sqlite3"
    init_order_schema(db_path)

    save_replenishment_order_atomic(
        db_path,
        order_no="ORD-2026-001",
        created_by="planner-a",
        lines=[
            OrderLineInput(sku="A001", boxes=3),
            OrderLineInput(sku="B002", boxes=5),
        ],
    )

    header_exists, lines = read_persisted_order_snapshot(db_path, "ORD-2026-001")
    assert header_exists is True
    assert lines == [("A001", 3), ("B002", 5)]


@pytest.mark.parametrize("raw", ["true", "1.5", "1.0", '"1"', "1000001"])
def test_atomic_writer_rejects_invalid_input(tmp_path: Path, raw: str) -> None:
    db = tmp_path / "non_integer.db"
    init_order_schema(db)
    with pytest.raises(ValueError, match="boxes"):
        save_replenishment_order_atomic(
            db, "p", "buyer", [OrderLineInput("A", json.loads(raw))]
        )
    with closing(sqlite3.connect(db)) as check:
        assert check.execute("SELECT * FROM orders").fetchall() == []
        assert check.execute("SELECT * FROM order_lines").fetchall() == []


@pytest.mark.parametrize("boxes", [1.5, 1_000_001])
def test_new_table_rejects_invalid_boxes_even_with_direct_sql(
    tmp_path: Path, boxes: float | int
) -> None:
    db = tmp_path / "constraint.db"
    init_order_schema(db)
    with closing(sqlite3.connect(db, isolation_level=None)) as writer:
        writer.execute("INSERT INTO orders VALUES ('p', 'buyer')")
        with pytest.raises(sqlite3.IntegrityError) as caught:
            writer.execute(
                "INSERT INTO order_lines (order_no, sku, boxes) VALUES ('p', 'A', ?)",
                (boxes,),
            )
        assert caught.value.sqlite_errorname == "SQLITE_CONSTRAINT_CHECK"
    with closing(sqlite3.connect(db)) as check:
        assert check.execute("SELECT * FROM orders").fetchall() == [("p", "buyer")]
        assert check.execute("SELECT * FROM order_lines").fetchall() == []


def test_compliant_atomic_order_rolls_back_completely_when_second_line_fails(
    tmp_path: Path,
) -> None:
    """Failure on line 2 rolls back header and line 1; independent read sees nothing."""
    db_path = tmp_path / "orders_rollback.sqlite3"
    init_order_schema(db_path)

    with pytest.raises(sqlite3.IntegrityError) as caught:
        save_replenishment_order_atomic(
            db_path,
            order_no="ORD-2026-BAD",
            created_by="planner-a",
            lines=[
                OrderLineInput(sku="A001", boxes=3),
                OrderLineInput(sku="B002", boxes=0),  # violates CHECK (boxes > 0)
            ],
        )

    assert caught.value.sqlite_errorname == "SQLITE_CONSTRAINT_CHECK"
    with closing(sqlite3.connect(db_path)) as check:
        assert check.execute("SELECT * FROM orders").fetchall() == []
        assert check.execute("SELECT * FROM order_lines").fetchall() == []

    # Independent connection verifies zero orphaned header or partial line rows
    header_exists, lines = read_persisted_order_snapshot(db_path, "ORD-2026-BAD")
    assert header_exists is False
    assert lines == []

    # Subsequent valid save with the same order_no succeeds cleanly (locks/conn released)
    save_replenishment_order_atomic(
        db_path,
        order_no="ORD-2026-BAD",
        created_by="planner-a",
        lines=[OrderLineInput(sku="A001", boxes=3)],
    )
    header_after, lines_after = read_persisted_order_snapshot(db_path, "ORD-2026-BAD")
    assert header_after is True
    assert lines_after == [("A001", 3)]
    with closing(sqlite3.connect(db_path)) as check:
        assert check.execute("SELECT order_no, created_by FROM orders").fetchall() == [
            ("ORD-2026-BAD", "planner-a")
        ]
        assert check.execute(
            "SELECT order_no, sku, boxes, typeof(boxes) FROM order_lines"
        ).fetchall() == [("ORD-2026-BAD", "A001", 3, "integer")]


def test_counterexample_partial_commit_leaves_corrupt_orphan_rows(
    tmp_path: Path,
) -> None:
    """Premature commits leave persisted header and line 1 after line 2 fails."""
    db_path = tmp_path / "orders_partial_corrupt.sqlite3"
    init_order_schema(db_path)

    with pytest.raises(sqlite3.IntegrityError):
        save_replenishment_order_partial_commit(
            db_path,
            order_no="ORD-2026-CORRUPT",
            created_by="planner-b",
            lines=[
                OrderLineInput(sku="A001", boxes=3),
                OrderLineInput(sku="B002", boxes=0),  # violates CHECK (boxes > 0)
            ],
        )

    # Independent connection observes leaked partial state!
    header_exists, lines = read_persisted_order_snapshot(db_path, "ORD-2026-CORRUPT")
    assert header_exists is True
    assert lines == [("A001", 3)]


def test_a4_primary_key_conflict_rolls_back_and_preserves_existing_order(
    tmp_path: Path,
) -> None:
    """A4: Duplicate primary key fails cleanly without mutating original header or lines."""
    db_path = tmp_path / "orders_pk_conflict.sqlite3"
    init_order_schema(db_path)

    save_replenishment_order_atomic(
        db_path,
        order_no="ORD-PK-001",
        created_by="planner-old",
        lines=[OrderLineInput(sku="OLD", boxes=3)],
    )

    with pytest.raises(sqlite3.IntegrityError) as exc_info:
        save_replenishment_order_atomic(
            db_path,
            order_no="ORD-PK-001",
            created_by="planner-new",
            lines=[
                OrderLineInput(sku="NEW-1", boxes=7),
                OrderLineInput(sku="NEW-2", boxes=9),
            ],
        )

    assert exc_info.value.sqlite_errorname == "SQLITE_CONSTRAINT_PRIMARYKEY"
    # Independent connection proves original header and lines remain untouched
    created_by, persisted_lines = read_persisted_order_detail(db_path, "ORD-PK-001")
    assert created_by == "planner-old"
    assert persisted_lines == [("OLD", 3)]


def test_a1_sqlite_foreign_key_ordering_and_enforcement(tmp_path: Path) -> None:
    """A1 & PY-DBT-002: Verify PRAGMA foreign_keys=ON outside active tx rejects orphan rows."""
    db_path = tmp_path / "orders_fk.sqlite3"
    init_order_schema(db_path)

    # Compliant explicit-tx connection enables FK outside tx and rejects missing parent
    conn_handle = open_sqlite_foreign_keys_verified(db_path)
    with closing(conn_handle) as conn:
        in_tx_before = conn.in_transaction
        assert in_tx_before is False
        fk_row = conn.execute("PRAGMA foreign_keys").fetchone()
        assert fk_row is not None and int(fk_row[0]) == 1
        conn.execute("BEGIN IMMEDIATE")
        try:
            with pytest.raises(sqlite3.IntegrityError) as fk_exc:
                conn.execute(
                    "INSERT INTO order_lines (order_no, sku, boxes) VALUES (?, ?, ?)",
                    ("MISSING-PARENT", "A001", 2),
                )
            assert fk_exc.value.sqlite_errorname == "SQLITE_CONSTRAINT_FOREIGNKEY"
        finally:
            if conn.in_transaction:
                conn.execute("ROLLBACK")

    # A4 direct proof: the specific connection handle is closed (not merely reconnectable)
    with pytest.raises(sqlite3.ProgrammingError):
        conn_handle.execute("SELECT 1")

    # Python 3.12+ PEP 249 autocommit=False path: enable FK BEFORE disabling autocommit
    if sys.version_info >= (3, 12):
        pep_conn = open_sqlite_pep249_with_foreign_keys(db_path)
        with closing(pep_conn) as conn:
            assert conn.in_transaction is True
            fk_row = conn.execute("PRAGMA foreign_keys").fetchone()
            assert fk_row is not None and int(fk_row[0]) == 1
            with pytest.raises(sqlite3.IntegrityError) as pep_fk_exc:
                conn.execute(
                    "INSERT INTO order_lines (order_no, sku, boxes) VALUES (?, ?, ?)",
                    ("MISSING-PARENT-312", "B002", 4),
                )
            assert pep_fk_exc.value.sqlite_errorname == "SQLITE_CONSTRAINT_FOREIGNKEY"
            conn.rollback()
        with pytest.raises(sqlite3.ProgrammingError):
            pep_conn.execute("SELECT 1")
    else:
        with pytest.raises(RuntimeError):
            open_sqlite_pep249_with_foreign_keys(db_path)


def test_a1_counterexample_pragma_foreign_keys_inside_active_tx_is_ignored(
    tmp_path: Path,
) -> None:
    """A1: Starting from explicit OFF, enabling foreign keys inside BEGIN has no effect."""
    db_path = tmp_path / "orders_fk_bug.sqlite3"
    init_order_schema(db_path)

    in_tx, fk_state = enable_sqlite_fk_inside_active_tx_bug(db_path)
    assert in_tx is True
    assert fk_state == 0

    # Independent connection sees the orphan child line persisted without any parent!
    header_exists, lines = read_persisted_order_snapshot(db_path, "NON-EXISTENT-PARENT")
    assert header_exists is False
    assert lines == [("ORPHAN-SKU", 1)]


def test_py_dbt_002_idempotent_submission_same_vs_conflicting_payload(
    tmp_path: Path,
) -> None:
    """PY-DBT-002: Same key + same payload is idempotent; same key + different payload conflicts."""
    db_path = tmp_path / "orders_idempotent.sqlite3"
    init_order_schema(db_path)

    first = submit_order_idempotent_sqlite(
        db_path,
        order_no="ORD-IDEM-1",
        created_by="planner-a",
        lines=[OrderLineInput(sku="A001", boxes=3)],
    )
    assert first.created is True
    assert first.lines == (("A001", 3),)

    replay = submit_order_idempotent_sqlite(
        db_path,
        order_no="ORD-IDEM-1",
        created_by="planner-a",
        lines=[OrderLineInput(sku="A001", boxes=3)],
    )
    assert replay.created is False
    assert replay.lines == (("A001", 3),)

    with pytest.raises(IdempotencyConflictError):
        submit_order_idempotent_sqlite(
            db_path,
            order_no="ORD-IDEM-1",
            created_by="planner-a",
            lines=[OrderLineInput(sku="A001", boxes=99)],
        )

    created_by, persisted_lines = read_persisted_order_detail(db_path, "ORD-IDEM-1")
    assert created_by == "planner-a"
    assert persisted_lines == [("A001", 3)]


def test_fk_enabled_cannot_be_disabled_inside_transaction(tmp_path: Path) -> None:
    path = tmp_path / "fk_on.sqlite3"
    init_order_schema(path)
    with closing(sqlite3.connect(path, isolation_level=None)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        assert conn.execute("PRAGMA foreign_keys").fetchone() == (1,)
        conn.execute("BEGIN")
        conn.execute("PRAGMA foreign_keys = OFF")
        assert conn.in_transaction
        assert conn.execute("PRAGMA foreign_keys").fetchone() == (1,)
        with pytest.raises(sqlite3.IntegrityError) as caught:
            conn.execute(
                "INSERT INTO order_lines (order_no,sku,boxes) VALUES ('absent','SKU',1)"
            )
        assert caught.value.sqlite_errorname == "SQLITE_CONSTRAINT_FOREIGNKEY"
        conn.execute("ROLLBACK")
    assert read_persisted_order_snapshot(path, "absent") == (False, [])
