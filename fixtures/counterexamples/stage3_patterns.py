"""Stage 3 runtime and design counterexamples passing baseline Ruff and strict mypy.

Each function or class here illustrates a real failure mode or inappropriate
engineering choice that baseline Ruff (E4/E7/E9/F/I/B006) and strict mypy cannot
reject on their own, paired with dedicated behavioral tests.
"""

from __future__ import annotations

import asyncio
import math
import threading
from collections.abc import Awaitable, Callable, Iterable, Mapping
from datetime import datetime
from pathlib import Path
from typing import TextIO

from examples.patterns.concurrency_and_net import (
    GatewayReadTimeoutError,
    OrderGateway,
    SubmitOrderRequest,
)
from examples.patterns.security_and_web import (
    ConfigValidationError,
    OrderResourceState,
    OrderUpdateRequest,
    ServiceConfig,
)
from examples.replenishment.importer import (
    ImportErrorRecord,
    ReplenishmentRecord,
    parse_replenishment_line,
)


def fetch_ambiguous_positional(
    u: str,
    t: int = 30,
    f: bool = False,
    retry: int = 3,
) -> dict[str, object]:
    """Counterexample for PY-NAM-001: cryptic names, unitless timeout, positional flags."""
    return {"u": u, "t": t, "f": f, "retry": retry}


def simulate_import_time_side_effect(side_effect_log: list[str]) -> str:
    """Counterexample for PY-MOD-001: triggers external side effect during initialization."""
    side_effect_log.append("eager_io_on_import")
    return "mutated_global_state"


def resolve_limit_truthy_bug(limit: int | None, *, default_limit: int = 100) -> int:
    """Counterexample for PY-OBJ-002: ``limit or default_limit`` silently replaces ``0``."""
    return limit or default_limit


class SharedTagsBrokenOrder:
    """Counterexample for PY-CLS-001: mutable class attribute shared by all instances."""

    tags: list[str] = []

    def __init__(self, order_id: str) -> None:
        self.order_id = order_id


def summarize_order_with_untyped_tuples(
    rows: Iterable[tuple[str, int, int]],
) -> dict[str, object]:
    """Contrast example for PY-CLS-002: positional raw tuples obscure field semantics."""
    total = 0
    for item in rows:
        total += item[1] * item[2]
    return {"total": total}


def extract_boxes_skipping_bool_check(payload: Mapping[str, object]) -> int:
    """Counterexample for PY-TYP-002: loose check accepts ``bool`` as ``int``."""
    raw = payload.get("boxes")
    if isinstance(raw, int) and raw > 0:
        return raw
    raise ValueError("invalid boxes")


def parse_boxes_swallowing_all_exceptions(raw: str) -> int:
    """Counterexample for PY-EXC-002: broad ``except BaseException`` suppresses signals."""
    try:
        if raw == "INTERRUPT":
            raise KeyboardInterrupt("simulated Ctrl-C")
        return int(raw)
    except BaseException:
        return 0


def count_lines_closes_borrowed_stream(stream: TextIO) -> int:
    """Counterexample for PY-RES-001: closes a caller-owned stream unconditionally."""
    try:
        return sum(1 for line in stream if line.strip())
    finally:
        stream.close()


def read_utf8_ignoring_errors_bug(path: Path) -> str:
    """Counterexample for PY-FIO-001: ``errors='ignore'`` silently drops corrupt bytes."""
    return path.read_bytes().decode("utf-8", errors="ignore")


def compute_remaining_with_wall_clock_bug(
    start_wall_seconds: float,
    timeout_seconds: float,
    current_wall_seconds: float,
) -> float:
    """Counterexample for PY-TIM-001: wall-clock jumps distort remaining timeout."""
    deadline = start_wall_seconds + timeout_seconds
    return deadline - current_wall_seconds


def naive_local_timestamp_bug() -> datetime:
    """Counterexample for PY-TIM-001: returns timezone-naive ``datetime.now()``."""
    return datetime.now()


def calculate_tax_with_float_bug(
    line_amounts: Iterable[float],
    tax_rate: float,
) -> float:
    """Counterexample for PY-NUM-001: IEEE 754 binary float + bank rounding without policy."""
    return sum(round(amount * tax_rate, 2) for amount in line_amounts)


class UnsafeBoundedInventoryCounter:
    """Counterexample for PY-CON-001: unlocked check-then-act allows deterministic overshoot."""

    def __init__(self, max_boxes: int) -> None:
        self.max_boxes = max_boxes
        self.reserved_boxes = 0

    def try_reserve_interleaved(
        self,
        delta: int,
        barrier: threading.Barrier,
    ) -> bool:
        """Deterministically interleave two threads between check and write."""
        if self.reserved_boxes + delta > self.max_boxes:
            return False
        snapshot = self.reserved_boxes
        barrier.wait(timeout=5.0)
        self.reserved_boxes = snapshot + delta
        return True


async def run_unbounded_task_fanout(
    items: list[str],
    worker_fn: Callable[[str], Awaitable[str]],
    *,
    max_concurrency: int,
) -> tuple[tuple[str, ...], int]:
    """Counterexample for PY-ASY-002: pre-creates N tasks upfront even with a Semaphore."""
    semaphore = asyncio.Semaphore(max_concurrency)
    created_tasks: list[asyncio.Task[str]] = []

    async def _guarded(item: str) -> str:
        async with semaphore:
            return await worker_fn(item)

    async with asyncio.TaskGroup() as group:
        for item in items:
            created_tasks.append(group.create_task(_guarded(item)))

    return tuple(task.result() for task in created_tasks), len(created_tasks)


def blind_retry_on_read_timeout_bug(
    gateway: OrderGateway,
    req: SubmitOrderRequest,
    *,
    max_attempts: int = 3,
) -> int:
    """Counterexample for PY-NET-001: blindly retries non-idempotent write after timeout."""
    attempts = 0
    while attempts < max_attempts:
        attempts += 1
        try:
            gateway.submit(req, timeout_seconds=5.0)
            return attempts
        except GatewayReadTimeoutError:
            continue
    return attempts


def load_service_config_leaking_cause(env: Mapping[str, str]) -> ServiceConfig:
    """Counterexample for PY-SEC-001 (A2): ``from exc`` exposes raw value in traceback."""
    base_url = env.get("APP_API_BASE_URL", "").strip()
    token = env.get("APP_API_TOKEN", "").strip()
    raw_timeout = env.get("APP_TIMEOUT_SECONDS", "5.0").strip()
    try:
        timeout = float(raw_timeout)
    except ValueError as exc:
        raise ConfigValidationError(
            "APP_TIMEOUT_SECONDS",
            "must be a valid decimal float",
        ) from exc
    if not math.isfinite(timeout):
        raise ConfigValidationError("APP_TIMEOUT_SECONDS", "must be finite")
    return ServiceConfig(
        api_base_url=base_url,
        api_token=token,
        timeout_seconds=timeout,
    )


def evaluate_if_match_returns_409_bug(
    current: OrderResourceState,
    req: OrderUpdateRequest,
) -> int:
    """Counterexample for PY-WEB-001 (A6): conflates failed ``If-Match`` with HTTP 409."""
    if req.if_match is not None and req.if_match != current.etag:
        return 409
    return 200


def accumulate_all_lines_in_memory(
    lines: Iterable[str],
) -> tuple[list[ReplenishmentRecord], list[ImportErrorRecord]]:
    """Contrast example for PY-MEM-001 (A5): retains every record & error linearly (O(N))."""
    records: list[ReplenishmentRecord] = []
    errors: list[ImportErrorRecord] = []
    for line_no, raw in enumerate(lines, start=1):
        outcome = parse_replenishment_line(line_no, raw)
        if isinstance(outcome, ReplenishmentRecord):
            records.append(outcome)
        elif isinstance(outcome, ImportErrorRecord):
            errors.append(outcome)
    return records, errors


def process_ai_candidates_drops_blanks_bug(
    candidates: Iterable[str],
) -> tuple[list[ReplenishmentRecord], list[ImportErrorRecord]]:
    """Counterexample for PY-LLM-001 (B6): silently loses blank candidates & skips SKU check."""
    valid: list[ReplenishmentRecord] = []
    rejected: list[ImportErrorRecord] = []
    for idx, line in enumerate(candidates, start=1):
        outcome = parse_replenishment_line(idx, line)
        if isinstance(outcome, ReplenishmentRecord):
            valid.append(outcome)
        elif isinstance(outcome, ImportErrorRecord):
            rejected.append(outcome)
    return valid, rejected


def audit_exit_code_only_false_green(exit_code: int, executed_count: int) -> bool:
    """Counterexample for PY-TST-001: treats ``exit_code == 0`` as passed when 0 tests ran."""
    del executed_count
    return exit_code == 0


def agent_infers_untested_minors_bug(
    planned_minors: Iterable[str],
    verified_minors: Iterable[str],
) -> tuple[str, ...]:
    """Counterexample for PY-AGT-001: falsely marks untested intermediate minors as verified."""
    verified_set = set(verified_minors)
    if "3.11" in verified_set and "3.14" in verified_set:
        return tuple(planned_minors)
    return tuple(sorted(verified_set))


def monolithic_import_prints_directly(lines: Iterable[str]) -> list[str]:
    """Counterexample for PY-ARC-001: couples parsing directly to formatted text output."""
    output_lines: list[str] = []
    for idx, raw in enumerate(lines, start=1):
        outcome = parse_replenishment_line(idx, raw)
        if isinstance(outcome, ReplenishmentRecord):
            output_lines.append(f"OK {outcome.sku} {outcome.units}")
        elif isinstance(outcome, ImportErrorRecord):
            output_lines.append(f"ERR {outcome.line_number} {outcome.code.value}")
    return output_lines


def inspect_public_exports_without_all(module_dict: Mapping[str, object]) -> list[str]:
    """Counterexample for PY-MOD-002: without ``__all__``, imported helpers leak publicly."""
    return sorted(name for name in module_dict if not name.startswith("_"))


def accept_arbitrary_library_upper_cap(requires_python: str) -> bool:
    """Counterexample for PY-PKG-001: blindly approves arbitrary upper Python caps."""
    return bool(requires_python.strip())
