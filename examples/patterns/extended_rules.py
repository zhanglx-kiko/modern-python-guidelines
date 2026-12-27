"""Compliant patterns for extended handbook rules (security, logging, web, data)."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import hmac
import json
import logging
import math
import os
import queue
import random
import secrets
import sqlite3
import sys
import tempfile
import time
from collections.abc import Awaitable, Callable, Generator, Iterable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal, Protocol
from zoneinfo import ZoneInfo


def find_user_name(conn: sqlite3.Connection, user_id: str) -> str | None:
    """Look up a user by id with a bound parameter. Ref: PY-SEC-002."""
    row = conn.execute("SELECT name FROM users WHERE id = ?", (user_id,)).fetchone()
    return None if row is None else str(row[0])


def build_echo_argv(message: str) -> list[str]:
    """Build an argv list; the message stays one data argument. Ref: PY-SEC-003."""
    return [sys.executable, "-c", "import sys; print(sys.argv[1])", message]


def parse_settings_json(raw: bytes) -> dict[str, object]:
    """Parse external settings as strict JSON pure data. Ref: PY-SEC-004.

    Rejects the non-standard constants NaN/Infinity/-Infinity, duplicate
    object keys at any depth, and floats that overflow to infinity. The
    result is only guaranteed to be plain JSON data; checking each field
    against the settings contract is still the caller's job.
    """

    def reject_constant(name: str) -> object:
        raise ValueError(f"non-standard JSON constant: {name}")

    def finite_float(text: str) -> float:
        value = float(text)
        if not math.isfinite(value):
            raise ValueError(f"non-finite JSON number: {text}")
        return value

    def no_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
        obj: dict[str, object] = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate JSON key: {key!r}")
            obj[key] = value
        return obj

    data: object = json.loads(
        raw,
        parse_constant=reject_constant,
        parse_float=finite_float,
        object_pairs_hook=no_duplicate_keys,
    )
    if not isinstance(data, dict):
        raise ValueError("settings must be a JSON object")
    for value in data.values():
        if not isinstance(value, (str, int, float, bool, list, dict, type(None))):
            raise ValueError("settings values must be plain JSON data")
    return data


def resolve_under_root(root: Path, user_path: str) -> Path:
    """Resolve user_path and require it under root. Ref: PY-SEC-005."""
    base = root.resolve()
    candidate = (base / user_path).resolve()
    if not candidate.is_relative_to(base):
        raise ValueError("path escapes allowed root")
    return candidate


def hash_password(password: str, salt: bytes) -> bytes:
    """Hash a password with PBKDF2-HMAC-SHA256. Ref: PY-SEC-006."""
    if not password:
        raise ValueError("password must not be empty")
    if not salt:
        raise ValueError("salt must not be empty; generate one per password")
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600_000)


def hash_password_new_salt(password: str) -> tuple[bytes, bytes]:
    """Hash with a fresh random salt; store (salt, digest). Ref: PY-SEC-006."""
    salt = secrets.token_bytes(16)
    return salt, hash_password(password, salt)


def verify_password(password: str, salt: bytes, expected: bytes) -> bool:
    """Constant-time digest comparison. Ref: PY-SEC-006."""
    return hmac.compare_digest(hash_password(password, salt), expected)


def new_token() -> str:
    """Generate an unpredictable token. Ref: PY-SEC-006."""
    return secrets.token_urlsafe(32)


def log_order_done(logger: logging.Logger, order_id: str, duration_ms: int) -> None:
    """Log with template + structured fields. Ref: PY-LOG-001."""
    logger.info(
        "order completed",
        extra={"order_id": order_id, "duration_ms": duration_ms},
    )


def mask_secret(value: str) -> str:
    """Mask a secret for logging: keep length only, no prefix. Ref: PY-LOG-002."""
    if len(value) <= 4:
        return "***"
    return f"***({len(value)})"


def level_for_outcome(*, recovered: bool, needs_human: bool) -> int:
    """Map an outcome to a log level by actionability. Ref: PY-LOG-003."""
    if needs_human:
        return logging.ERROR
    if recovered:
        return logging.WARNING
    return logging.INFO


def fresh_cart() -> list[str]:
    """Return independent state per test. Ref: PY-TST-002."""
    return []


def clamp_page_size(size: int) -> int:
    """Cap page size at 100; reject non-positive or non-int. Ref: PY-TST-003.

    Only the upper bound is clamped (a server-side cap). Zero, negatives,
    bools, floats and NaN are caller bugs and raise instead of being
    quietly rewritten to a plausible-looking value.
    """
    if type(size) is not int or size <= 0:
        raise ValueError("page size must be a positive int")
    return min(size, 100)


class FakeClock:
    """Deterministic clock fake for the time boundary. Ref: PY-TST-004."""

    def __init__(self, now: float) -> None:
        self._now = now

    def now(self) -> float:
        return self._now

    def advance(self, seconds: float) -> None:
        self._now += seconds


def is_expired(clock: FakeClock, deadline: float) -> bool:
    """Real expiry logic under test; only the clock is faked. Ref: PY-TST-004."""
    return clock.now() >= deadline


def paginate(
    items: list[tuple[str, int]], *, cursor: tuple[str, int] | None, limit: int
) -> tuple[list[tuple[str, int]], tuple[str, int] | None]:
    """Keyset-paginate by (created_at, id) with a server-side cap. Ref: PY-WEB-002.

    A limit above the cap is truncated to the cap; a non-positive or
    non-int limit is a caller bug and raises rather than being clamped.
    """
    if type(limit) is not int or limit <= 0:
        raise ValueError("limit must be a positive int")
    capped = min(limit, 100)
    ordered = sorted(items)
    rest = [row for row in ordered if cursor is None or row > cursor]
    page = rest[:capped]
    nxt = page[-1] if len(rest) > capped else None
    return page, nxt


def error_envelope(code: str, message: str, request_id: str) -> dict[str, str]:
    """Build a safe structured error body. Ref: PY-WEB-003."""
    return {"code": code, "message": message, "request_id": request_id}


def serialize_user_v1(user_id: str, name: str) -> dict[str, str]:
    """Additive evolution: new fields join, old ones stay. Ref: PY-WEB-004."""
    return {"id": user_id, "name": name, "display_name": name}


def fetch_names_batched(conn: sqlite3.Connection, ids: list[str]) -> dict[str, str]:
    """Fetch many rows in one query. Ref: PY-DBT-003."""
    if not ids:
        return {}
    marks = ",".join("?" for _ in ids)
    rows = conn.execute(
        f"SELECT id, name FROM users WHERE id IN ({marks})", ids
    ).fetchall()
    return {str(r[0]): str(r[1]) for r in rows}


def migration_plan() -> list[str]:
    """Expand-contract steps for renaming a column. Ref: PY-DBT-004."""
    return [
        "add new column (nullable)",
        "backfill and dual-write",
        "switch reads to new column",
        "drop old column after verification",
        "if a step fails: stop, keep old column, forward-fix or roll back reads",
    ]


def ttl_with_jitter(base_seconds: int, rand: random.Random) -> float:
    """TTL jittered downward by up to 20%. Ref: PY-DBT-005.

    Jitter only shortens the TTL, so a key never lives past the freshness
    bound that ``base_seconds`` promises, while keys written together
    still expire at spread-out times.
    """
    if type(base_seconds) is not int or base_seconds <= 0:
        raise ValueError("base_seconds must be a positive int")
    return base_seconds * rand.uniform(0.8, 1.0)


def cli_exit_code(*, usage_error: bool, failures: int) -> int:
    """Map CLI outcome to an exit code. Ref: PY-CLI-001."""
    if usage_error:
        return 2
    return 1 if failures else 0


def parse_positive_int(raw: str) -> int:
    """argparse type callable rejecting non-positive values. Ref: PY-CLI-002."""
    value = int(raw)
    if value <= 0:
        raise argparse.ArgumentTypeError(f"must be positive, got {value}")
    return value


def time_call(fn: Callable[[], int], *, repeat: int = 3) -> tuple[int, float]:
    """Run fn and return (result, best seconds). Ref: PY-PER-001."""
    if type(repeat) is not int or repeat < 1:
        raise ValueError("repeat must be a positive int")
    best = float("inf")
    result = 0
    for _ in range(repeat):
        start = time.perf_counter()
        result = fn()
        best = min(best, time.perf_counter() - start)
    return result, best


def insert_users_batched(conn: sqlite3.Connection, rows: list[tuple[str, str]]) -> None:
    """Insert many rows with one executemany. Ref: PY-PER-002."""
    conn.executemany("INSERT INTO users VALUES (?, ?)", rows)


def can_checkout(*, is_active: bool, item_count: int) -> bool:
    """Predicate-style boolean naming. Ref: PY-NAM-002."""
    return is_active and item_count > 0


def shared_status_label(status: str) -> str:
    """Leaf-module style helper with no imports back. Ref: PY-MOD-003."""
    return {"open": "待处理", "done": "已完成"}.get(status, status)


@dataclass(frozen=True)
class MoneyKey:
    """Frozen value object: eq/hash generated consistently. Ref: PY-OBJ-003."""

    currency: str
    cents: int


def iter_lines_closing(lines: Iterable[str]) -> Generator[str, None, None]:
    """Yield stripped non-empty lines; closing propagates inward. Ref: PY-ITR-002."""
    iterator = iter(lines)
    try:
        for line in iterator:
            stripped = line.strip()
            if stripped:
                yield stripped
    finally:
        close = getattr(iterator, "close", None)
        if callable(close):
            close()


def discount_cents(total_cents: int, *, vip: bool) -> int:
    """Pure pricing decision, no IO. Ref: PY-FUN-003."""
    return total_cents * 9 // 10 if vip else total_cents


class Pricer(Protocol):
    """Structural interface for pricing. Ref: PY-CLS-003."""

    def price_cents(self, sku: str) -> int: ...


def total_with_pricer(pricer: Pricer, skus: list[str]) -> int:
    """Depend on the Protocol shape, not a concrete class. Ref: PY-CLS-003."""
    return sum(pricer.price_cents(sku) for sku in skus)


class DiscountedPricer:
    """Composition: wrap any Pricer instead of subclassing one. Ref: PY-CLS-003."""

    def __init__(self, inner: Pricer, *, percent_off: int) -> None:
        self._inner = inner
        self._percent_off = percent_off

    def price_cents(self, sku: str) -> int:
        return self._inner.price_cents(sku) * (100 - self._percent_off) // 100


OrderStatus = Literal["open", "paid", "shipped"]


def status_label(status: OrderStatus) -> str:
    """Closed value set checked statically. Ref: PY-TYP-003."""
    return {"open": "待支付", "paid": "已支付", "shipped": "已发货"}[status]


def validate_rows(rows: list[dict[str, object]], *, max_errors: int = 50) -> list[str]:
    """Collect row errors with locations, capped. Ref: PY-VAL-002.

    Every row is checked so the truncation note can report the real
    total; exactly hitting ``max_errors`` is not truncation.
    """
    if type(max_errors) is not int or max_errors < 1:
        raise ValueError("max_errors must be a positive int")
    errors: list[str] = []
    total = 0
    for i, row in enumerate(rows, start=1):
        sku = row.get("sku")
        if not isinstance(sku, str) or not sku.strip():
            total += 1
            if len(errors) < max_errors:
                errors.append(f"row {i}: sku must be non-blank str")
        qty = row.get("qty")
        if type(qty) is not int or qty <= 0:
            total += 1
            if len(errors) < max_errors:
                errors.append(f"row {i}: qty must be positive int")
    if total > max_errors:
        errors.append(f"stopped: showing {max_errors} of {total} errors")
    return errors


class DomainError(Exception):
    """Base for domain failures. Ref: PY-EXC-003."""

    retryable = False
    code = "domain_error"


class TransientError(DomainError):
    """Retry may succeed. Ref: PY-EXC-003."""

    retryable = True
    code = "transient_error"


def write_text_atomic(path: Path, content: str) -> None:
    """Write via temp file + os.replace. Ref: PY-FIO-002.

    Line endings are normalized to LF (same contract as PY-FIO-001).
    When replacing an existing file its permission bits are carried
    over, since mkstemp creates the temp file as 0600; ownership,
    ACLs and xattrs are not preserved by an atomic replace.
    """
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(normalized)
        if path.exists():
            os.chmod(tmp_name, path.stat().st_mode & 0o7777)
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def to_shanghai_date(moment_utc: datetime) -> str:
    """Convert at the display boundary with zoneinfo. Ref: PY-TIM-002."""
    if moment_utc.tzinfo is None or moment_utc.utcoffset() is None:
        raise ValueError("moment_utc must be timezone-aware")
    local = moment_utc.astimezone(ZoneInfo("Asia/Shanghai"))
    return local.date().isoformat()


def make_bounded_queue(maxsize: int = 100) -> queue.Queue[int]:
    """Bounded queue: producers feel backpressure. Ref: PY-CON-002."""
    if maxsize <= 0:
        raise ValueError("maxsize must be positive; 0 would mean unbounded")
    return queue.Queue(maxsize=maxsize)


class DeadlineExceededError(TimeoutError):
    """Our own deadline expired (not an inner TimeoutError). Ref: PY-ASY-003."""


async def fetch_with_deadline(coro: Awaitable[int], seconds: float) -> int:
    """Await with a deadline; cancellation still propagates. Ref: PY-ASY-003.

    A bare ``TimeoutError`` does not prove our deadline fired: the awaited
    code may raise one itself. ``timeout.expired()`` tells the two apart,
    so only an actually-expired deadline becomes DeadlineExceededError;
    an inner TimeoutError and external CancelledError pass through as-is.
    """
    if isinstance(seconds, bool) or not math.isfinite(seconds) or seconds < 0:
        close = getattr(coro, "close", None)
        if callable(close):
            close()
        raise ValueError("seconds must be a finite, non-negative number")
    timeout = asyncio.timeout(seconds)
    try:
        async with timeout:
            return await coro
    except TimeoutError as exc:
        if timeout.expired():
            raise DeadlineExceededError(f"deadline of {seconds}s exceeded") from exc
        raise


class ClientPoolConfig:
    """Explicit pool limits for a shared HTTP client. Ref: PY-NET-002."""

    def __init__(self, max_connections: int = 50) -> None:
        if type(max_connections) is not int or max_connections <= 0:
            raise ValueError("max_connections must be a positive explicit bound")
        self.max_connections = max_connections


def optional_feature_hint(module_name: str) -> str:
    """Actionable hint when an optional dependency is missing. Ref: PY-PKG-002."""
    return f"install the extra providing {module_name} to enable this feature"


@dataclass(frozen=True)
class PromptVersion:
    """Versioned prompt + model config. Ref: PY-LLM-002."""

    name: str
    version: int
    prompt: str
    model: str
    temperature: float


def diff_scope_ok(changed: list[str], allowed_prefixes: tuple[str, ...]) -> bool:
    """Check every changed file is in scope. Ref: PY-AGT-002.

    Paths are normalized segment by segment first: ``src/../secret.py``
    must not sneak through on its ``src/`` prefix, and absolute paths
    or any ``..`` segment are rejected outright.
    """

    def normalize(raw: str) -> str | None:
        parts = []
        for segment in raw.replace("\\", "/").split("/"):
            if segment in ("", "."):
                continue
            if segment == "..":
                return None
            parts.append(segment)
        if raw.startswith(("/", "\\")) or (len(raw) > 1 and raw[1] == ":"):
            return None
        return "/".join(parts)

    roots: list[str] = []
    for prefix in allowed_prefixes:
        root = normalize(prefix)
        if not root:
            return False
        roots.append(root)
    for raw in changed:
        path = normalize(raw)
        if not path:
            return False
        if not any(path == root or path.startswith(root + "/") for root in roots):
            return False
    return True
