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

from examples.replenishment.importer import (
    MAX_BOXES_PER_RECORD,
    validate_boxes,
    validate_sku,
)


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
    with closing(open_sqlite_foreign_keys_verified(db_path)) as conn:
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
                        CHECK (typeof(boxes) = 'integer' AND boxes <= 1000000)
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS order_lines_by_order ON order_lines(order_no)"
            )
            conn.execute("COMMIT")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise


def _order_text(value: object, field: str) -> str:
    """Require nonblank Unicode without changing the caller's spelling."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be nonblank text")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{field} must be valid Unicode") from exc
    return value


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


def read_persisted_order_snapshot(
    db_path: Path,
    order_no: str,
) -> tuple[bool, list[tuple[str, int]]]:
    """Open an independent SQLite connection to verify final persisted state."""
    created_by, persisted_lines = read_persisted_order_detail(db_path, order_no)
    return created_by is not None, persisted_lines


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


class InsufficientStockError(Exception):
    """At least one line of the reservation could not be filled."""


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
