"""Compliant patterns for extended handbook rules (security, logging, web, data)."""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import contextvars
import hashlib
import hmac
import importlib
import json
import logging
import math
import os
import queue
import random
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import (
    Awaitable,
    Callable,
    Generator,
    Iterable,
    Iterator,
    Mapping,
    MutableMapping,
    Sequence,
)
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from types import ModuleType, TracebackType
from typing import Final, Literal, NewType, Protocol, Self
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


def cli_exit_code(
    *, usage_error: bool, runtime_error: bool = False, failures: int = 0
) -> int:
    """Map CLI outcome to an exit code. Ref: PY-CLI-001.

    Same table as handbook chapter 17: 0 success, 2 usage error,
    1 runtime failure, 3 batch finished with some records rejected.
    Partial failure must not reuse 2, or scripts cannot tell a bad
    invocation apart from bad data.
    """
    if usage_error:
        return 2
    if runtime_error:
        return 1
    return 3 if failures else 0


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
    """Base for domain failures. Ref: PY-EXC-003.

    Carries machine-readable fields (``code`` on the class,
    ``entity_id`` per instance); the message is for humans.
    """

    retryable = False
    code = "domain_error"

    def __init__(self, message: str, *, entity_id: str | None = None) -> None:
        super().__init__(message)
        self.entity_id = entity_id


class TransientError(DomainError):
    """Retry may succeed. Ref: PY-EXC-003."""

    retryable = True
    code = "transient_error"


def write_text_atomic(path: Path, content: str, *, durable: bool = False) -> None:
    """Write via temp file + os.replace. Ref: PY-FIO-002.

    Line endings are normalized to LF (same contract as PY-FIO-001).
    When replacing an existing file its permission bits are carried
    over, since mkstemp creates the temp file as 0600; ownership,
    ACLs and xattrs are not preserved by an atomic replace. Pass
    ``durable=True`` when the write must survive power loss: the temp
    file is fsynced before the replace and, on POSIX, the directory
    after it. Windows cannot open a directory this way, so there the
    file fsync is the strongest guarantee available here.
    """
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(normalized)
            if durable:
                fh.flush()
                os.fsync(fh.fileno())
        if path.exists():
            os.chmod(tmp_name, path.stat().st_mode & 0o7777)
        os.replace(tmp_name, path)
        if durable and os.name == "posix":
            dir_fd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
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
    """Explicit pool limits for a shared HTTP client. Ref: PY-NET-002.

    Pool bound, connect/read timeouts and the pool-full behaviour are
    all stated up front instead of inherited from library defaults.
    """

    def __init__(
        self,
        max_connections: int = 50,
        *,
        connect_timeout: float = 5.0,
        read_timeout: float = 30.0,
        pool_full: Literal["wait", "error"] = "error",
    ) -> None:
        if type(max_connections) is not int or max_connections <= 0:
            raise ValueError("max_connections must be a positive explicit bound")
        for name, value in (
            ("connect_timeout", connect_timeout),
            ("read_timeout", read_timeout),
        ):
            if isinstance(value, bool) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be a positive finite number")
        if pool_full not in ("wait", "error"):
            raise ValueError("pool_full must be 'wait' or 'error'")
        self.max_connections = max_connections
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout
        self.pool_full = pool_full


def optional_feature_hint(module_name: str) -> str:
    """Actionable hint when an optional dependency is missing. Ref: PY-PKG-002."""
    return f"install the extra providing {module_name} to enable this feature"


@dataclass(frozen=True)
class PromptVersion:
    """Versioned prompt + model config. Ref: PY-LLM-002.

    ``model="latest"`` is rejected: it names whatever the provider
    serves today, so a past request could never be traced back.
    """

    name: str
    version: int
    prompt: str
    model: str
    temperature: float

    def __post_init__(self) -> None:
        if type(self.version) is not int or self.version < 1:
            raise ValueError("version must be a positive int")
        if not self.prompt.strip():
            raise ValueError("prompt must not be blank")
        if not self.model.strip() or self.model == "latest":
            raise ValueError("model must name a pinned model, not 'latest'")
        if not math.isfinite(self.temperature) or self.temperature < 0:
            raise ValueError("temperature must be a finite, non-negative number")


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


# --- Second-round coverage: the other main cases of the short rules above.
# Each symbol below is registered in its rule file next to the first example.


def sorted_users(conn: sqlite3.Connection, sort_key: str) -> list[str]:
    """Sort by a whitelisted identifier; values stay bound. Ref: PY-SEC-002.

    Column names cannot be bound parameters, so the external key only
    ever selects from a fixed mapping written in code.
    """
    columns = {"name": "name", "id": "id"}
    column = columns.get(sort_key)
    if column is None:
        raise ValueError(f"unknown sort key: {sort_key!r}")
    rows = conn.execute(f"SELECT name FROM users ORDER BY {column}").fetchall()
    return [str(r[0]) for r in rows]


def search_users(conn: sqlite3.Connection, name: str | None) -> list[str]:
    """Dynamic condition: fixed skeleton, value still bound. Ref: PY-SEC-002."""
    if name is None:
        rows = conn.execute("SELECT name FROM users ORDER BY id").fetchall()
    else:
        rows = conn.execute(
            "SELECT name FROM users WHERE name = ? ORDER BY id", (name,)
        ).fetchall()
    return [str(r[0]) for r in rows]


_ALLOWED_TOOLS: Final = frozenset({"echo-tool", "report-tool"})


def argv_for_tool(tool: str, user_value: str) -> list[str]:
    """Allowlisted tool + ``--`` before external input. Ref: PY-SEC-003.

    Without the separator a value like ``--force`` would be read as an
    option of the tool, not as the data it is.
    """
    if tool not in _ALLOWED_TOOLS:
        raise ValueError(f"tool not in allowlist: {tool!r}")
    return [tool, "--", user_value]


def run_echo_safely(message: str, *, timeout: float = 5.0) -> str:
    """Run a subprocess with timeout, captured output, minimal env.

    Ref: PY-SEC-003. No shell, the executable is fixed, the message is
    one argv entry, and only PATH is inherited -- secrets stay out of
    both argv (visible in the process list) and the child environment.
    """
    if isinstance(timeout, bool) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be a positive finite number")
    env = {"PATH": os.environ.get("PATH", "")}
    done = subprocess.run(
        build_echo_argv(message),
        shell=False,
        capture_output=True,
        text=True,
        timeout=timeout,
        env=env,
        check=True,
    )
    return done.stdout.strip()


def validate_settings_fields(data: dict[str, object]) -> dict[str, object]:
    """Check parsed settings against the contract. Ref: PY-SEC-004.

    Parsing as strict JSON is only half the job; field types and ranges
    are checked before anything trusts the values.
    """
    port = data.get("port")
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("port must be an int in 1..65535")
    debug = data.get("debug", False)
    if not isinstance(debug, bool):
        raise ValueError("debug must be a bool")
    return {"port": port, "debug": debug}


_REQUEST_ID: contextvars.ContextVar[str] = contextvars.ContextVar(
    "request_id", default="-"
)


class _RequestIdFilter(logging.Filter):
    """Copy the contextvar into each record. Ref: PY-LOG-001."""

    def filter(self, record: logging.LogRecord) -> bool:
        setattr(record, "request_id", _REQUEST_ID.get())
        return True


def bind_request_id(
    logger: logging.Logger, request_id: str
) -> logging.LoggerAdapter[logging.Logger]:
    """Attach a correlation id once, not per log line. Ref: PY-LOG-001.

    ``contextvars`` alone does not reach log records; the filter is
    what writes the value in. The adapter carries it for this logger.
    """
    _REQUEST_ID.set(request_id)
    if not any(isinstance(f, _RequestIdFilter) for f in logger.filters):
        logger.addFilter(_RequestIdFilter())
    return logging.LoggerAdapter(logger, {"request_id": request_id})


def log_order_template(logger: logging.Logger, order_id: str) -> None:
    """Template + lazy args, not a pre-built string. Ref: PY-LOG-001."""
    logger.info("order %s completed", order_id)


def log_failure_once(logger: logging.Logger, exc: Exception, secret: str) -> None:
    """Log at the handling boundary, with stack, secret masked.

    Ref: PY-LOG-002. ``logger.exception`` keeps the traceback; only the
    masked form of the secret is allowed anywhere near the record.
    """
    logger.exception("request failed token=%s", mask_secret(secret), exc_info=exc)


def diagnostic_level(*, debug_enabled: bool) -> int:
    """DEBUG only when explicitly switched on. Ref: PY-LOG-003."""
    return logging.DEBUG if debug_enabled else logging.INFO


@contextlib.contextmanager
def isolated_env(name: str, value: str) -> Iterator[None]:
    """Set an env var for one test and restore it after. Ref: PY-TST-002."""
    sentinel = object()
    previous: object = os.environ.get(name, sentinel)
    os.environ[name] = value
    try:
        yield
    finally:
        if previous is sentinel:
            os.environ.pop(name, None)
        else:
            os.environ[name] = str(previous)


_ERROR_STATUS: Final = {
    "bad_request": 400,
    "unauthorized": 401,
    "forbidden": 403,
    "not_found": 404,
    "conflict": 409,
    "validation": 422,
    "internal": 500,
}


def http_error(kind: str, request_id: str) -> tuple[int, dict[str, str]]:
    """Status code for the class, ``code`` for the detail. Ref: PY-WEB-003."""
    status = _ERROR_STATUS.get(kind)
    if status is None:
        raise ValueError(f"unknown error kind: {kind!r}")
    messages = {
        400: "请求不合法",
        401: "未登录",
        403: "无权访问",
        404: "资源不存在",
        409: "状态冲突",
        422: "校验未通过",
        500: "服务内部错误",
    }
    code = kind.upper()
    return status, error_envelope(code, messages[status], request_id)


def validation_error_response(
    field_errors: dict[str, str], request_id: str
) -> tuple[int, dict[str, object]]:
    """Per-field validation errors the client can point at. Ref: PY-WEB-003."""
    body: dict[str, object] = {
        "code": "VALIDATION",
        "message": "校验未通过",
        "request_id": request_id,
        "fields": dict(field_errors),
    }
    return 422, body


def unknown_error_response(request_id: str) -> tuple[int, dict[str, str]]:
    """Unknown failures get one generic 500 body. Ref: PY-WEB-003.

    The exception itself belongs in the server log, not in here.
    """
    return http_error("internal", request_id)


def bind_user_update(payload: Mapping[str, object]) -> dict[str, object]:
    """Whitelist binding: unknown fields ignored, never assigned.

    Ref: PY-WEB-004. Copying the whole request body into a model is
    how an ``is_admin`` field a client invents becomes real.
    """
    allowed = ("name", "display_name")
    return {key: payload[key] for key in allowed if key in payload}


def read_user_response(payload: Mapping[str, object]) -> tuple[str, str]:
    """Client side: ignore response fields it does not know. Ref: PY-WEB-004."""
    return str(payload["id"]), str(payload["name"])


def recent_users(conn: sqlite3.Connection, limit: int) -> list[tuple[str, str]]:
    """Only needed columns, stable order, bounded rows. Ref: PY-DBT-003."""
    if type(limit) is not int or limit <= 0:
        raise ValueError("limit must be a positive int")
    rows = conn.execute(
        "SELECT id, name FROM users ORDER BY created_at, id LIMIT ?", (limit,)
    ).fetchall()
    return [(str(r[0]), str(r[1])) for r in rows]


def apply_migration_steps(
    steps: Sequence[str], applied: set[str], run: Callable[[str], None]
) -> list[str]:
    """Idempotent migration runner with a version record. Ref: PY-DBT-004.

    Steps already recorded in ``applied`` are skipped, so re-running a
    half-finished migration does not redo finished work.
    """
    done_now: list[str] = []
    for step in steps:
        if step in applied:
            continue
        run(step)
        applied.add(step)
        done_now.append(step)
    return done_now


class BoundedTtlCache:
    """Capacity-bounded cache with negative caching. Ref: PY-DBT-005.

    Positive entries live ``ttl`` seconds missing keys are
    remembered only briefly so a flood of lookups for absent data does
    not all fall through to the store, and the oldest entry is evicted
    once ``maxsize`` is reached. The clock is injected for tests.
    """

    def __init__(
        self,
        *,
        maxsize: int,
        ttl: float,
        negative_ttl: float,
        clock: Callable[[], float],
    ) -> None:
        if type(maxsize) is not int or maxsize <= 0:
            raise ValueError("maxsize must be a positive int")
        if ttl <= 0 or negative_ttl <= 0 or negative_ttl > ttl:
            raise ValueError("need 0 < negative_ttl <= ttl")
        self._maxsize = maxsize
        self._ttl = ttl
        self._negative_ttl = negative_ttl
        self._clock = clock
        self._entries: dict[str, tuple[object, float]] = {}
        self._lock = threading.Lock()

    def get_or_load(self, key: str, load: Callable[[], object]) -> object:
        """Return the cached value, loading once under the lock.

        Holding the lock across ``load`` is the single-flight part: a
        hot key expiring does not send every waiter to the store.
        ``None`` from ``load`` means "absent" and is cached briefly.
        """
        with self._lock:
            now = self._clock()
            hit = self._entries.get(key)
            if hit is not None and hit[1] > now:
                return hit[0]
            value = load()
            lifetime = self._negative_ttl if value is None else self._ttl
            self._entries.pop(key, None)
            while len(self._entries) >= self._maxsize:
                self._entries.pop(next(iter(self._entries)))
            self._entries[key] = (value, now + lifetime)
            return value

    def __len__(self) -> int:
        return len(self._entries)


def emit_batch_results(
    results: Sequence[tuple[str, bool]],
    out: Callable[[str], None],
    err: Callable[[str], None],
) -> int:
    """Results to stdout, per-item failures to stderr. Ref: PY-CLI-001.

    Completed items are still reported when others fail; the exit code
    (3 for partial failure) is what scripts branch on.
    """
    failures = 0
    for name, ok in results:
        if ok:
            out(f"ok {name}")
        else:
            failures += 1
            err(f"failed {name}")
    return cli_exit_code(usage_error=False, failures=failures)


def build_cli_parser() -> argparse.ArgumentParser:
    """Entry-point validation declared, not hand-rolled. Ref: PY-CLI-002.

    ``choices`` bounds the format, the mutually exclusive group rejects
    ``--json --text`` together, and the dangerous switch defaults off.
    """
    parser = argparse.ArgumentParser(prog="importer")
    parser.add_argument("--format", choices=("json", "csv"), default="json")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--json", action="store_true")
    group.add_argument("--text", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--yes", action="store_true", help="confirm the overwrite")
    return parser


def plan_dangerous_action(*, dry_run: bool, confirmed: bool) -> str:
    """Preview by default; execute only on explicit confirm. Ref: PY-CLI-002."""
    if dry_run:
        return "preview"
    if not confirmed:
        raise ValueError("refusing to overwrite without --yes (or use --dry-run)")
    return "execute"


def compare_before_after(
    before: Callable[[], int], after: Callable[[], int], *, repeat: int = 3
) -> dict[str, float]:
    """Same input, same result, then compare timings. Ref: PY-PER-001.

    A faster version that returns something else is not an
    optimization, so the result check comes before the numbers.
    """
    before_result, before_seconds = time_call(before, repeat=repeat)
    after_result, after_seconds = time_call(after, repeat=repeat)
    if before_result != after_result:
        raise ValueError(f"result changed: before={before_result} after={after_result}")
    return {"before_seconds": before_seconds, "after_seconds": after_seconds}


def insert_users_chunked(
    conn: sqlite3.Connection, rows: Sequence[tuple[str, str]], *, chunk_size: int
) -> int:
    """Batch writes in capped chunks; returns chunk count. Ref: PY-PER-002."""
    if type(chunk_size) is not int or chunk_size <= 0:
        raise ValueError("chunk_size must be a positive int")
    chunks = 0
    for start in range(0, len(rows), chunk_size):
        conn.executemany(
            "INSERT INTO users VALUES (?, ?)", rows[start : start + chunk_size]
        )
        chunks += 1
    return chunks


def index_users_by_id(users: Sequence[tuple[str, str]]) -> dict[str, str]:
    """Plural collection in, ``name_by_id`` mapping out. Ref: PY-NAM-002."""
    name_by_id = {user_id: name for user_id, name in users}
    return name_by_id


class Notifier(Protocol):
    """What the order service needs, nothing more. Ref: PY-MOD-003."""

    def notify(self, message: str) -> None: ...


class OrderService:
    """Dependency inverted: the notifier is injected. Ref: PY-MOD-003.

    The service neither imports nor constructs a concrete notifier, so
    no import cycle can form through it.
    """

    def __init__(self, notifier: Notifier) -> None:
        self._notifier = notifier

    def place_order(self, order_id: str) -> str:
        self._notifier.notify(f"order {order_id} placed")
        return order_id


def price_order_edge(
    read_total: Callable[[], int],
    write_total: Callable[[int], None],
    *,
    vip: bool,
) -> int:
    """Thin IO edge around the pure pricing rule. Ref: PY-FUN-003.

    Reading and writing happen here; the decision stays in
    ``discount_cents`` where it can be tested without any IO.
    """
    total = discount_cents(read_total(), vip=vip)
    write_total(total)
    return total


MAX_PAGE_SIZE: Final = 100
UserId = NewType("UserId", str)
OrderId = NewType("OrderId", str)


def greeting_for_user(user_id: UserId, name_by_id: Mapping[UserId, str]) -> str:
    """NewType keeps user and order ids apart statically. Ref: PY-TYP-003."""
    return f"hello {name_by_id[user_id]}"


def apply_single_command(state: MutableMapping[str, int], key: str, qty: int) -> None:
    """Single command: fail fast, nothing half-applied. Ref: PY-VAL-002.

    Aggregation is for batch input; one command stops at the first
    problem before touching state.
    """
    if not key.strip():
        raise ValueError("key must be non-blank")
    if type(qty) is not int or qty <= 0:
        raise ValueError("qty must be a positive int")
    state[key] = state.get(key, 0) + qty


class PermanentError(DomainError):
    """Retrying will not help (validation, permission). Ref: PY-EXC-003."""

    retryable = False
    code = "permanent_error"


def should_retry(exc: Exception) -> bool:
    """Retry decided by type, never by message text. Ref: PY-EXC-003."""
    return isinstance(exc, DomainError) and exc.retryable


def domain_error_fields(exc: DomainError) -> dict[str, object]:
    """Boundary conversion reads fields, not prose. Ref: PY-EXC-003."""
    return {"code": exc.code, "retryable": exc.retryable, "entity_id": exc.entity_id}


@contextlib.contextmanager
def managed_lines(lines: Iterable[str]) -> Iterator[Generator[str, None, None]]:
    """``closing`` wrapper: break still closes the source. Ref: PY-ITR-002."""
    gen = iter_lines_closing(lines)
    with contextlib.closing(gen):
        yield gen


class BoundedWorkQueue:
    """Bounded queue with a stated full/close policy. Ref: PY-CON-002.

    ``put`` raises ``queue.Full`` instead of growing without bound
    (backpressure the producer must handle), ``depth`` is the number
    monitoring watches, and ``close`` drains accepted items before
    returning them -- accepted work is not dropped on shutdown.
    """

    def __init__(self, maxsize: int = 100) -> None:
        self._queue: queue.Queue[int] = make_bounded_queue(maxsize)
        self._closed = False

    def put(self, item: int) -> None:
        if self._closed:
            raise ValueError("queue is closed")
        self._queue.put_nowait(item)

    def depth(self) -> int:
        return self._queue.qsize()

    def close_and_drain(self) -> list[int]:
        self._closed = True
        drained: list[int] = []
        while True:
            try:
                drained.append(self._queue.get_nowait())
            except queue.Empty:
                return drained


def nested_deadline_budget(
    outer_seconds: float, inner_seconds: Sequence[float], *, parallel: bool
) -> float:
    """Inner budgets must fit inside the outer one. Ref: PY-ASY-003.

    Serial inners add up; parallel inners cost the slowest one. Either
    way the outer deadline keeps the remainder as headroom, and an
    inner plan that already exceeds it is rejected up front.
    """
    if outer_seconds <= 0 or any(s <= 0 for s in inner_seconds):
        raise ValueError("budgets must be positive")
    needed = max(inner_seconds, default=0.0) if parallel else sum(inner_seconds)
    if needed >= outer_seconds:
        raise ValueError("inner budgets leave no headroom inside the outer deadline")
    return outer_seconds - needed


class PoolExhaustedError(RuntimeError):
    """Pool is full and the configured policy is to error. Ref: PY-NET-002."""


class SharedHttpClient:
    """One client reused for the application's life. Ref: PY-NET-002.

    Stands in for an httpx/requests client: constructed once with an
    explicit :class:`ClientPoolConfig`, reused per request (no new
    handshake each time), and closed explicitly at shutdown. A full
    pool follows the configured policy instead of queueing forever
    behind the caller's back.
    """

    def __init__(self, config: ClientPoolConfig | None = None) -> None:
        self.config = config or ClientPoolConfig()
        self._in_use = 0
        self._closed = False
        self.requests_served = 0

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    def acquire(self) -> None:
        if self._closed:
            raise ValueError("client is closed")
        if self._in_use >= self.config.max_connections:
            raise PoolExhaustedError(
                f"pool full at {self.config.max_connections} connections"
            )
        self._in_use += 1

    def release(self) -> None:
        if self._in_use <= 0:
            raise ValueError("release without acquire")
        self._in_use -= 1
        self.requests_served += 1

    @property
    def in_use(self) -> int:
        return self._in_use

    def close(self) -> None:
        self._closed = True

    @property
    def closed(self) -> bool:
        return self._closed


def load_optional_feature(module_name: str, extra: str) -> ModuleType:
    """Import an optional dependency or explain how to get it.

    Ref: PY-PKG-002. The core package keeps working without the extra;
    only the feature that needs it fails, and it fails with the
    install command instead of a bare ``ModuleNotFoundError``.
    """
    try:
        return importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            f"this feature needs the {extra!r} extra: "
            f"install it with `pip install 'app[{extra}]'`"
        ) from exc


def parse_config_with_stdlib(raw: str) -> dict[str, object]:
    """Standard library first: JSON needs no third-party parser.

    Ref: PY-PKG-002.
    """
    data: object = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("config must be a JSON object")
    return data


def prompt_eval_gate(
    *, candidate_passed: int, total: int, baseline_rate: float
) -> bool:
    """A prompt/model change ships only if evals hold up. Ref: PY-LLM-002."""
    if type(total) is not int or total <= 0:
        raise ValueError("total must be a positive int")
    if not 0 <= candidate_passed <= total:
        raise ValueError("candidate_passed must be within 0..total")
    return candidate_passed / total >= baseline_rate


def prompt_request_log_fields(config: PromptVersion) -> dict[str, object]:
    """What each request records so it can be traced. Ref: PY-LLM-002."""
    return {
        "prompt_name": config.name,
        "prompt_version": config.version,
        "model": config.model,
    }
