"""Counterexamples for extended handbook rules. Do not copy into production."""

from __future__ import annotations

import hashlib
import json
import logging
import pickle
import queue
import sqlite3
import time
from collections.abc import Awaitable, Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path


def find_user_name_unsafe(conn: sqlite3.Connection, user_id: str) -> str | None:
    """Counterexample for PY-SEC-002: interpolates input into SQL text."""
    sql = f"SELECT name FROM users WHERE id = '{user_id}'"
    row = conn.execute(sql).fetchone()
    return None if row is None else str(row[0])


def build_echo_command_unsafe(message: str) -> str:
    """Counterexample for PY-SEC-003: input becomes part of a shell string."""
    return f"echo {message}"


def parse_settings_pickle_unsafe(raw: bytes) -> object:
    """Counterexample for PY-SEC-004: unpickling untrusted bytes runs code."""
    return pickle.loads(raw)


def join_under_root_unsafe(root: Path, user_path: str) -> Path:
    """Counterexample for PY-SEC-005: naive join allows ../ escape."""
    return root / user_path


def hash_password_fast_unsafe(password: str) -> str:
    """Counterexample for PY-SEC-006: fast unsalted hash for passwords."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def log_order_done_unsafe(logger: logging.Logger, order_id: str) -> None:
    """Counterexample for PY-LOG-001: pre-formatted string, no fields."""
    logger.info(f"order {order_id} completed somehow")


def describe_secret_unsafe(value: str) -> str:
    """Counterexample for PY-LOG-002: full secret would enter the log."""
    return f"token={value}"


def level_for_outcome_unsafe(*, recovered: bool, needs_human: bool) -> int:
    """Counterexample for PY-LOG-003: everything is ERROR."""
    return logging.ERROR


SHARED_CART: list[str] = []


def shared_cart_unsafe() -> list[str]:
    """Counterexample for PY-TST-002: module-level shared mutable state."""
    return SHARED_CART


def clamp_page_size_unsafe(size: int) -> int:
    """Counterexample for PY-TST-003: no lower bound, zero slips through."""
    return min(size, 100)


def is_expired_unsafe(deadline: float) -> bool:
    """Counterexample for PY-TST-004: reads the real clock directly."""
    return time.time() > deadline


def paginate_unsafe(items: list[int], *, limit: int) -> list[int]:
    """Counterexample for PY-WEB-002: no cap, client can request everything."""
    return items[:limit]


def error_envelope_unsafe(exc: Exception) -> dict[str, str]:
    """Counterexample for PY-WEB-003: leaks internal exception text."""
    return {"error": f"{type(exc).__name__}: {exc}"}


def serialize_user_unsafe(user_id: str, name: str) -> dict[str, str]:
    """Counterexample for PY-WEB-004: renames id, breaking old clients."""
    return {"user_id": user_id, "name": name}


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


def migration_plan_unsafe() -> list[str]:
    """Counterexample for PY-DBT-004: rename in place with the release."""
    return ["rename column in place and deploy together"]


def ttl_fixed_unsafe(base_seconds: int) -> float:
    """Counterexample for PY-DBT-005: identical TTLs expire together."""
    return float(base_seconds)


def cli_exit_code_unsafe(*, usage_error: bool, failures: int) -> int:
    """Counterexample for PY-CLI-001: always success, callers cannot tell."""
    return 0


def parse_positive_int_unsafe(raw: str) -> int:
    """Counterexample for PY-CLI-002: accepts zero/negative silently."""
    return int(raw)


def sum_squares_slow_unsafe(n: int) -> int:
    """Counterexample for PY-PER-001: unmeasured quadratic-feeling loop."""
    total = 0
    for i in range(n):
        for _ in range(1):
            total += i * i
    return total


def insert_users_one_by_one_unsafe(
    conn: sqlite3.Connection, rows: list[tuple[str, str]]
) -> None:
    """Counterexample for PY-PER-002: one round trip per row."""
    for row in rows:
        conn.execute("INSERT INTO users VALUES (?, ?)", row)


def checkout_flag_unsafe(*, not_disabled: bool, items: int) -> bool:
    """Counterexample for PY-NAM-002: negated boolean, unclear collection."""
    return not_disabled and items > 0


def status_label_with_local_import_unsafe(status: str) -> str:
    """Counterexample for PY-MOD-003: local import hides a cycle."""

    return json.dumps({"status": status}, ensure_ascii=False)


@dataclass
class MoneyKeyUnsafe:
    """Counterexample for PY-OBJ-003: mutable yet hashable by identity mix."""

    currency: str
    cents: int


def iter_lines_eager_unsafe(lines: Iterable[str]) -> list[str]:
    """Counterexample for PY-ITR-002: materializes everything up front."""
    return [line.strip() for line in lines if line.strip()]


def discount_with_clock_unsafe(total_cents: int) -> int:
    """Counterexample for PY-FUN-003: hidden clock dependency inside logic."""
    hour = time.localtime().tm_hour
    return total_cents * 9 // 10 if hour < 12 else total_cents


class BasePricerUnsafe:
    """Counterexample for PY-CLS-003: inherit just to reuse one method."""

    def price_cents(self, sku: str) -> int:
        return len(sku) * 100


def status_label_unsafe(status: str) -> str:
    """Counterexample for PY-TYP-003: any string accepted, typos slip."""
    return {"open": "待支付", "paid": "已支付"}.get(status, "未知")


def validate_rows_unsafe(rows: list[dict[str, object]]) -> list[str]:
    """Counterexample for PY-VAL-002: stops at the first error."""
    for i, row in enumerate(rows, start=1):
        if not isinstance(row.get("sku"), str):
            return [f"row {i}: sku must be str"]
    return []


def raise_bare_unsafe() -> None:
    """Counterexample for PY-EXC-003: bare RuntimeError, no semantics."""
    raise RuntimeError("something failed")


def write_text_direct_unsafe(path: Path, content: str) -> None:
    """Counterexample for PY-FIO-002: crash mid-write corrupts the file."""
    path.write_text(content, encoding="utf-8")


def to_local_date_unsafe(moment_utc: datetime) -> str:
    """Counterexample for PY-TIM-002: fixed offset pretends to be a zone."""
    return (moment_utc + timedelta(hours=8)).date().isoformat()


def make_unbounded_queue_unsafe() -> queue.Queue[int]:
    """Counterexample for PY-CON-002: unbounded growth under overload."""
    return queue.Queue()


async def fetch_no_deadline_unsafe(coro: Awaitable[int]) -> int:
    """Counterexample for PY-ASY-003: waits forever on a stuck peer."""
    return await coro


def pool_config_unbounded_unsafe() -> dict[str, int]:
    """Counterexample for PY-NET-002: no pool bound configured."""
    return {"max_connections": 0}


def optional_feature_hint_unsafe(module_name: str) -> str:
    """Counterexample for PY-PKG-002: cryptic failure for missing extra."""
    return "error"


def prompt_config_unsafe() -> dict[str, str]:
    """Counterexample for PY-LLM-002: unversioned prompt in a dict."""
    return {"prompt": "summarize this", "model": "latest"}


def diff_scope_ok_unsafe(changed: list[str]) -> bool:
    """Counterexample for PY-AGT-002: any scope accepted."""
    return True
