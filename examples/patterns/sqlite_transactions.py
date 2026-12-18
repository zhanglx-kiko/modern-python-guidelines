"""Compliant SQLite atomic transaction example for PY-DBT-001.

Uses ``isolation_level=None`` with explicit ``BEGIN IMMEDIATE`` / ``COMMIT`` /
``ROLLBACK`` and ``contextlib.closing`` so connection closing and transaction
boundaries behave identically across CPython 3.11, 3.14, and 3.15 without relying
on legacy implicit DML transaction quirks.
"""

from __future__ import annotations

import sqlite3
import sys
from collections.abc import Sequence
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path


class IdempotencyConflictError(Exception):
    """Raised when an existing order key is re-submitted with a different payload."""


@dataclass(frozen=True, slots=True)
class IdempotentOrderResult:
    """Result of an idempotent order submission backed by SQLite constraints."""

    order_no: str
    created: bool
    created_by: str
    lines: tuple[tuple[str, int], ...]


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


def open_sqlite_pep249_with_foreign_keys(db_path: Path) -> sqlite3.Connection:
    """Python 3.12+ pattern: enable and verify foreign keys BEFORE ``autocommit=False``.

    Ref: PY-DBT-002. Connecting directly with ``autocommit=False`` opens a
    transaction immediately, causing subsequent ``PRAGMA foreign_keys = ON`` to
    become a silent no-op. Connect with ``autocommit=True`` first, enable and
    verify ``PRAGMA foreign_keys == 1``, then switch ``conn.autocommit = False``.
    """
    if sys.version_info >= (3, 12):
        conn = sqlite3.connect(db_path, autocommit=True)
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            row = conn.execute("PRAGMA foreign_keys").fetchone()
            if row is None or int(row[0]) != 1:
                raise RuntimeError("SQLite failed to enable PRAGMA foreign_keys")
            conn.autocommit = False
        except BaseException:
            conn.close()
            raise
        return conn
    raise RuntimeError("sqlite3 autocommit parameter requires Python 3.12 or later")


@dataclass(frozen=True, slots=True)
class OrderLineInput:
    """Input line item persisted within an order transaction."""

    sku: str
    boxes: int


def init_order_schema(db_path: Path) -> None:
    """Initialize order header and line tables with foreign-key and check constraints."""
    with closing(sqlite3.connect(db_path, isolation_level=None)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("BEGIN IMMEDIATE")
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS orders (
                    order_no TEXT PRIMARY KEY,
                    created_by TEXT NOT NULL CHECK (length(trim(created_by)) > 0)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS order_lines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_no TEXT NOT NULL REFERENCES orders(order_no),
                    sku TEXT NOT NULL CHECK (length(trim(sku)) > 0),
                    boxes INTEGER NOT NULL CHECK (boxes > 0)
                )
                """
            )
            conn.execute("COMMIT")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise


def save_replenishment_order_atomic(
    db_path: Path,
    order_no: str,
    created_by: str,
    lines: Sequence[OrderLineInput],
) -> None:
    """Persist an order header and all line items in one atomic SQLite transaction.

    Ref: PY-DBT-001. If any line fails validation or database constraints, the
    entire transaction rolls back so no orphan order header or partial lines
    remain persisted, and the connection is deterministically closed.
    """
    with closing(sqlite3.connect(db_path, isolation_level=None)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("BEGIN IMMEDIATE")
        try:
            conn.execute(
                "INSERT INTO orders (order_no, created_by) VALUES (?, ?)",
                (order_no, created_by),
            )
            for item in lines:
                conn.execute(
                    "INSERT INTO order_lines (order_no, sku, boxes) VALUES (?, ?, ?)",
                    (order_no, item.sku, item.boxes),
                )
            conn.execute("COMMIT")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise


def read_persisted_order_snapshot(
    db_path: Path,
    order_no: str,
) -> tuple[bool, list[tuple[str, int]]]:
    """Open an independent SQLite connection to verify final persisted state."""
    with closing(open_sqlite_foreign_keys_verified(db_path)) as conn:
        header = conn.execute(
            "SELECT order_no FROM orders WHERE order_no = ?",
            (order_no,),
        ).fetchone()
        rows = conn.execute(
            "SELECT sku, boxes FROM order_lines WHERE order_no = ? ORDER BY id",
            (order_no,),
        ).fetchall()
        persisted_lines = [(str(sku), int(boxes)) for sku, boxes in rows]
        return header is not None, persisted_lines


def read_persisted_order_detail(
    db_path: Path,
    order_no: str,
) -> tuple[str | None, list[tuple[str, int]]]:
    """Open an independent SQLite connection to read full persisted header and lines."""
    with closing(open_sqlite_foreign_keys_verified(db_path)) as conn:
        header = conn.execute(
            "SELECT created_by FROM orders WHERE order_no = ?",
            (order_no,),
        ).fetchone()
        rows = conn.execute(
            "SELECT sku, boxes FROM order_lines WHERE order_no = ? ORDER BY id",
            (order_no,),
        ).fetchall()
        created_by = str(header[0]) if header is not None else None
        persisted_lines = [(str(sku), int(boxes)) for sku, boxes in rows]
        return created_by, persisted_lines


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
