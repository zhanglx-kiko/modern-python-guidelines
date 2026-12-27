"""Counterexamples for extended handbook rules. Do not copy into production."""

from __future__ import annotations

import hashlib
import logging
import pickle
import queue
import sqlite3
import time
from collections.abc import Awaitable, Generator, Iterable
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch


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


class CheckoutMockingInternalUnsafe:
    """Counterexample for PY-TST-004: the test mocks its own collaborator.

    ``discount_cents`` is part of the logic under test, not an external
    boundary. Mocking it makes the "test" assert whatever the mock was
    told to return, so a broken real discount still passes.
    """

    def discount_cents(self, total_cents: int) -> int:
        return total_cents // 10

    def total_cents(self, subtotal_cents: int) -> int:
        return subtotal_cents - self.discount_cents(subtotal_cents)

    def total_as_mocked_in_test(self) -> int:
        with patch.object(self, "discount_cents", return_value=999) as mocked:
            result = self.total_cents(1000)
            mocked.assert_called_once_with(1000)
            return result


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
    """Counterexample for PY-PER-001: quadratic loop nobody measured."""
    total = 0
    for i in range(n):
        for _ in range(n):
            total += i * i
    return total // max(n, 1)


def insert_users_one_by_one_unsafe(
    conn: sqlite3.Connection, rows: list[tuple[str, str]]
) -> None:
    """Counterexample for PY-PER-002: one round trip per row."""
    for row in rows:
        conn.execute("INSERT INTO users VALUES (?, ?)", row)


def checkout_flag_unsafe(*, not_disabled: bool, items: int) -> bool:
    """Counterexample for PY-NAM-002: negated boolean, unclear collection."""
    return not_disabled and items > 0


def status_label_local_import_unsafe(status: str) -> str:
    """Counterexample for PY-MOD-003: local import hides a cycle.

    Same result as the compliant shared helper; the only difference is
    where the import sits. Re-importing an already-loaded module is just
    a sys.modules lookup, not a re-execution, so the real cost here is
    structural: the dependency (and any cycle behind it) stays hidden
    from the module's top-level import graph.
    """
    from examples.patterns.extended_rules import shared_status_label

    return shared_status_label(status)


class MoneyKeyUnsafe:
    """Counterexample for PY-OBJ-003: hash follows a mutable field."""

    def __init__(self, currency: str, cents: int) -> None:
        self.currency = currency
        self.cents = cents

    def __eq__(self, other: object) -> bool:
        return isinstance(other, MoneyKeyUnsafe) and (self.currency, self.cents) == (
            other.currency,
            other.cents,
        )

    def __hash__(self) -> int:
        return hash((self.currency, self.cents))


def iter_lines_unclosed_unsafe(lines: Iterable[str]) -> Generator[str, None, None]:
    """Counterexample for PY-ITR-002: inner generator never closed on break."""
    for line in lines:
        stripped = line.strip()
        if stripped:
            yield stripped


def discount_with_clock_unsafe(total_cents: int) -> int:
    """Counterexample for PY-FUN-003: hidden clock dependency inside logic."""
    hour = time.localtime().tm_hour
    return total_cents * 9 // 10 if hour < 12 else total_cents


class DeepPricerHierarchyUnsafe:
    """Counterexample for PY-CLS-003: three layers to reuse one method.

    The VIP pricer only wants pricing, but inheriting the chain drags in
    report export and audit hooks it must stub out or inherit broken.
    """

    class ReportExporter:
        def export_pdf(self) -> bytes:
            raise NotImplementedError

    class BasePricer(ReportExporter):
        def price_cents(self, sku: str) -> int:
            return len(sku) * 100

        def audit_log(self) -> str:
            raise NotImplementedError

    class VipPricer(BasePricer):
        def price_cents(self, sku: str) -> int:
            return len(sku) * 90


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


def to_new_york_date_fixed_offset_unsafe(moment_utc: datetime) -> str:
    """Counterexample for PY-TIM-002: fixed -5 pretends to be New York.

    -5 is only EST (winter). In summer New York is EDT (-4), so dates
    near midnight come out a day early.
    """
    return (moment_utc + timedelta(hours=-5)).date().isoformat()


def make_unbounded_queue_unsafe() -> queue.Queue[int]:
    """Counterexample for PY-CON-002: unbounded growth under overload."""
    return queue.Queue()


async def fetch_no_deadline_unsafe(coro: Awaitable[int]) -> int:
    """Counterexample for PY-ASY-003: waits forever on a stuck peer."""
    return await coro


def pool_config_unbounded_unsafe() -> dict[str, int | None]:
    """Counterexample for PY-NET-002: pool bound left unset (unbounded)."""
    return {"max_connections": None}  # None = no bound in httpx-style limits


def optional_feature_hint_unsafe(module_name: str) -> str:
    """Counterexample for PY-PKG-002: cryptic failure for missing extra."""
    return "error"


def prompt_config_unsafe() -> dict[str, str]:
    """Counterexample for PY-LLM-002: unversioned prompt in a dict."""
    return {"prompt": "summarize this", "model": "latest"}


def diff_scope_ok_unsafe(changed: list[str]) -> bool:
    """Counterexample for PY-AGT-002: any scope accepted."""
    return True


# --- Second-round counterexamples matching the added compliant patterns.


def sorted_users_unsafe(conn: sqlite3.Connection, sort_key: str) -> list[str]:
    """Counterexample for PY-SEC-002: external input becomes an identifier."""
    rows = conn.execute(f"SELECT name FROM users ORDER BY {sort_key}").fetchall()
    return [str(r[0]) for r in rows]


def argv_for_tool_unsafe(tool_from_user: str, user_value: str) -> list[str]:
    """Counterexample for PY-SEC-003: any tool, value read as options."""
    return [tool_from_user, user_value]


def argv_with_secret_unsafe(token: str) -> list[str]:
    """Counterexample for PY-SEC-003: secret visible in the process list."""
    return ["report-tool", "--token", token]


def settings_fields_unchecked_unsafe(data: dict[str, object]) -> dict[str, object]:
    """Counterexample for PY-SEC-004: parsed JSON trusted as-is."""
    return data


def log_prefixed_unsafe(logger: logging.Logger, request_id: str, order_id: str) -> None:
    """Counterexample for PY-LOG-001: hand-written prefix, pre-built string."""
    logger.info(f"[{request_id}] order {order_id} completed")


def log_failure_unsafe(logger: logging.Logger, exc: Exception, secret: str) -> None:
    """Counterexample for PY-LOG-002: no stack, secret in plain text."""
    logger.error("request failed: %s token=%s", exc, secret)


def set_env_unsafe(name: str, value: str) -> None:
    """Counterexample for PY-TST-002: env change leaks into later tests."""
    import os

    os.environ[name] = value


def http_error_unsafe(kind: str, exc: Exception) -> tuple[int, dict[str, str]]:
    """Counterexample for PY-WEB-003: invented status, internal text leaked."""
    return 599, {"error": f"{kind}: {exc}"}


def bind_user_update_unsafe(payload: dict[str, object]) -> dict[str, object]:
    """Counterexample for PY-WEB-004: whole body assigned, is_admin included."""
    return dict(payload)


def recent_users_unsafe(conn: sqlite3.Connection) -> list[tuple[object, ...]]:
    """Counterexample for PY-DBT-003: SELECT * with no order and no bound."""
    return conn.execute("SELECT * FROM users").fetchall()


def rerun_migration_unsafe(steps: list[str], run: object) -> list[str]:
    """Counterexample for PY-DBT-004: every step re-runs, record or not."""
    assert callable(run)
    for step in steps:
        run(step)
    return list(steps)


class UnboundedCacheUnsafe:
    """Counterexample for PY-DBT-005: no expiry, no capacity, no negative TTL."""

    def __init__(self) -> None:
        self._entries: dict[str, object] = {}

    def get_or_load(self, key: str, load: object) -> object:
        assert callable(load)
        if key not in self._entries:
            self._entries[key] = load()
        return self._entries[key]

    def __len__(self) -> int:
        return len(self._entries)


def emit_batch_results_unsafe(results: list[tuple[str, bool]], out: object) -> int:
    """Counterexample for PY-CLI-001: failures mixed into stdout, exit 0."""
    assert callable(out)
    for name, ok in results:
        out(f"{'ok' if ok else 'failed'} {name}")
    return 0


def plan_dangerous_action_unsafe(*, dry_run: bool, confirmed: bool) -> str:
    """Counterexample for PY-CLI-002: overwrites without asking anyone."""
    return "execute"


def claim_speedup_unsafe() -> str:
    """Counterexample for PY-PER-001: speedup claimed, nothing measured."""
    return "now 10x faster"


def insert_users_unbounded_batch_unsafe(
    conn: sqlite3.Connection, rows: list[tuple[str, str]]
) -> int:
    """Counterexample for PY-PER-002: one giant batch, no chunk cap."""
    conn.executemany("INSERT INTO users VALUES (?, ?)", rows)
    return 1


def get_user_unsafe(users: dict[str, str], user_id: str) -> str:
    """Counterexample for PY-NAM-002: a 'get' that mutates its input."""
    return users.setdefault(user_id, "unknown")


class _HardwiredNotifierUnsafe:
    def notify(self, message: str) -> None:
        self.last = message


class OrderServiceHardwiredUnsafe:
    """Counterexample for PY-MOD-003: concrete dependency built inside."""

    def __init__(self) -> None:
        self._notifier = _HardwiredNotifierUnsafe()

    def place_order(self, order_id: str) -> str:
        self._notifier.notify(f"order {order_id} placed")
        return order_id


def price_order_mixed_unsafe(totals: list[int]) -> int:
    """Counterexample for PY-FUN-003: clock read and mutation inside logic."""
    hour = time.localtime().tm_hour
    total = totals[0] * 9 // 10 if hour < 12 else totals[0]
    totals[0] = total
    return total


def greeting_for_id_unsafe(any_id: str, name_by_id: dict[str, str]) -> str:
    """Counterexample for PY-TYP-003: order id passes where user id belongs."""
    return f"hello {name_by_id[any_id]}"


def should_retry_unsafe(exc: Exception) -> bool:
    """Counterexample for PY-EXC-003: retry decided by matching prose."""
    return "timeout" in str(exc)


def apply_single_command_unsafe(state: dict[str, int], key: str, qty: int) -> None:
    """Counterexample for PY-VAL-002: state touched before validation."""
    state[key] = state.get(key, 0) + qty
    if qty <= 0:
        raise ValueError("qty must be positive")


class DroppingQueueUnsafe:
    """Counterexample for PY-CON-002: shutdown drops accepted work."""

    def __init__(self) -> None:
        self._items: list[int] = []

    def put(self, item: int) -> None:
        self._items.append(item)

    def close_and_drain(self) -> list[int]:
        self._items.clear()
        return []


def inner_budget_unsafe(outer_seconds: float, inner_count: int) -> list[float]:
    """Counterexample for PY-ASY-003: each inner gets the whole budget."""
    return [outer_seconds] * inner_count


def new_client_per_request_unsafe() -> dict[str, object]:
    """Counterexample for PY-NET-002: fresh client (and handshake) per call."""
    return {"max_connections": None, "closed": False}


def import_optional_unsafe(module_name: str) -> object:
    """Counterexample for PY-PKG-002: bare import, cryptic failure."""
    import importlib

    return importlib.import_module(module_name)


def promote_prompt_unsafe(candidate_passed: int, total: int) -> bool:
    """Counterexample for PY-LLM-002: ships without looking at evals."""
    return True
