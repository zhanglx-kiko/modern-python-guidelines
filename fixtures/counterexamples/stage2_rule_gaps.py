"""Counterexamples for Stage 2 rules demonstrating runtime flaws beyond baseline checks.

All functions in this module are valid under the repository's current baseline
Ruff and strict mypy configuration, proving why dedicated
behavioral tests and code review are essential.
"""

from __future__ import annotations

import asyncio
import copy
import sqlite3
from collections.abc import Iterable, Sequence
from contextlib import closing
from pathlib import Path

from examples.patterns.async_cancellation import ResourceTracker
from examples.patterns.core_patterns import OrderDraft
from examples.patterns.sqlite_transactions import OrderLineInput


def clone_order_draft_shallow(
    draft: OrderDraft,
    *,
    new_order_no: str,
) -> OrderDraft:
    """Counterexample for PY-OBJ-001: shallow copy shares nested mutable containers.

    ``copy.copy(draft)`` allocates a new top-level ``OrderDraft`` but reuses the
    exact same ``lines`` list, ``OrderLine`` instances, and ``notes`` dictionary.
    """
    cloned = copy.copy(draft)
    cloned.order_no = new_order_no
    return cloned


def count_then_collect_exhausts_iterator(
    raw_skus: Iterable[str],
) -> tuple[int, list[str]]:
    """Counterexample for PY-ITR-001: two passes exhaust single-pass iterators.

    Works on reusable lists, yet silently returns an empty SKU list when passed
    a generator or file iterator because the first counting pass drains it.
    """
    total_seen = sum(1 for _ in raw_skus)
    valid_skus = [raw.strip() for raw in raw_skus if raw.strip()]
    return total_seen, valid_skus


async def run_swallowing_cancellation(
    step_id: str,
    tracker: ResourceTracker,
    started_event: asyncio.Event,
    release_event: asyncio.Event,
) -> str:
    """Counterexample for PY-ASY-001: catches ``CancelledError`` without re-raising.

    Returning a fallback string suppresses cancellation so callers observe a
    normal completed task (``task.cancelled() is False``) and structured
    concurrency primitives cannot rely on cancellation propagation.
    """
    tracker.acquire(step_id)
    try:
        started_event.set()
        await release_event.wait()
        return f"done:{step_id}"
    except asyncio.CancelledError:
        tracker.events.append(f"swallowed:{step_id}")
        return f"swallowed:{step_id}"
    finally:
        tracker.release(step_id)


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
