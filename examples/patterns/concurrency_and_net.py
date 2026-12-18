"""Compliant concurrency, bounded async batching, and outbound retry policy patterns.

Covers PY-CON-001 (B3), PY-ASY-002 (A3), and PY-NET-001.
"""

from __future__ import annotations

import asyncio
import math
import random
import threading
import time
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from examples.patterns.time_and_money import DeadlineBudget


class BoundedInventoryCounter:
    """Thread-safe bounded box reservation counter protecting a compound invariant.

    Ref: PY-CON-001. Protects the full check-and-increment critical section with
    ``threading.Lock`` so neither standard GIL CPython nor free-threaded builds
    can lose updates or exceed ``max_boxes``.
    """

    def __init__(self, max_boxes: int) -> None:
        if max_boxes < 0:
            raise ValueError("max_boxes must be >= 0")
        self._lock = threading.Lock()
        self._max_boxes = max_boxes
        self._reserved_boxes = 0

    def try_reserve(self, delta: int) -> bool:
        """Atomically reserve ``delta`` boxes if total stays within ``max_boxes``."""
        if delta < 1:
            raise ValueError("delta must be >= 1")
        with self._lock:
            if self._reserved_boxes + delta > self._max_boxes:
                return False
            self._reserved_boxes += delta
            return True

    def snapshot(self) -> int:
        with self._lock:
            return self._reserved_boxes


@dataclass(frozen=True, slots=True)
class BoundedBatchMetrics:
    """Observable execution bounds produced by ``run_bounded_async_batch``."""

    results: tuple[str, ...]
    peak_active_workers: int
    worker_task_count: int


async def run_bounded_async_batch(
    items: Iterable[str],
    worker_fn: Callable[[str], Awaitable[str]],
    *,
    max_concurrency: int,
    queue_maxsize: int,
) -> BoundedBatchMetrics:
    """Process an async stream with BOTH bounded concurrency AND bounded task creation.

    Ref: PY-ASY-002. A bare ``Semaphore`` inside an unbounded comprehension still
    pre-allocates N tasks in memory; pairing a fixed worker pool inside
    ``asyncio.TaskGroup`` with a bounded ``asyncio.Queue`` bounds both active
    critical-section concurrency and queued/created tasks.
    """
    if max_concurrency < 1:
        raise ValueError("max_concurrency must be >= 1")
    if queue_maxsize < 1:
        raise ValueError("queue_maxsize must be >= 1")

    queue: asyncio.Queue[tuple[int, str] | None] = asyncio.Queue(maxsize=queue_maxsize)
    produced = 0
    ordered_results: dict[int, str] = {}
    active = 0
    peak_active = 0

    async def _producer() -> None:
        nonlocal produced
        for index, item in enumerate(items):
            await queue.put((index, item))
            produced += 1
        for _ in range(max_concurrency):
            await queue.put(None)

    async def _worker() -> None:
        nonlocal active, peak_active
        while True:
            entry = await queue.get()
            if entry is None:
                return
            index, item = entry
            active += 1
            peak_active = max(peak_active, active)
            try:
                ordered_results[index] = await worker_fn(item)
            finally:
                active -= 1

    async with asyncio.TaskGroup() as group:
        producer = group.create_task(_producer())
        workers = [group.create_task(_worker()) for _ in range(max_concurrency)]
        pending = {producer, *workers}
        while pending:
            done, pending = await asyncio.wait(
                pending, return_when=asyncio.FIRST_COMPLETED
            )
            # A cancelled child alone does not abort a TaskGroup. Leave its
            # body to cancel and join the others, including a blocked put().
            if any(task.cancelled() for task in done):
                raise asyncio.CancelledError

    # Results cost O(N). Index the full input range so a gap cannot pass silently.
    ordered = tuple(ordered_results[idx] for idx in range(produced))
    return BoundedBatchMetrics(
        results=ordered,
        peak_active_workers=peak_active,
        worker_task_count=len(workers),
    )


class ExternalCallError(Exception):
    """Base error raised by offline simulated external gateways."""


class TransientGatewayError(ExternalCallError):
    """Confirmed not applied, e.g. failure before transmission. Status alone is insufficient."""


class GatewayReadTimeoutError(ExternalCallError):
    """Read timeout after request transmission: remote state is UNKNOWN."""


class PermanentClientError(ExternalCallError):
    """Definitive rejection of this attempt. Earlier unknown writes stay unresolved."""


class SubmitStatus(StrEnum):
    """Explicit outcome states distinguishing confirmed failure from unknown state."""

    SUCCEEDED = "succeeded"
    PERMANENT_FAILURE = "permanent_failure"
    UNKNOWN_PENDING_RECONCILE = "unknown_pending_reconcile"
    BUDGET_EXHAUSTED = "budget_exhausted"


@dataclass(frozen=True, slots=True)
class SubmitOrderRequest:
    """Outbound order submission request with optional idempotency key."""

    order_no: str
    boxes: int
    idempotency_key: str | None = None


@dataclass(frozen=True, slots=True)
class SubmitOrderOutcome:
    """Structured outcome returned by ``submit_order_with_policy``."""

    status: SubmitStatus
    attempts: int
    receipt_id: str | None = None
    reason: str = ""


class OrderGateway(Protocol):
    """Offline-testable protocol abstracting external HTTP/RPC clients."""

    def submit(self, req: SubmitOrderRequest, *, timeout_seconds: float) -> str: ...


def _jitter(base: float) -> float:
    return random.uniform(0, base)


def submit_order_with_policy(
    gateway: OrderGateway,
    req: SubmitOrderRequest,
    *,
    per_call_timeout_seconds: float,
    total_budget_seconds: float,
    max_attempts: int = 3,
    backoff_seconds: float = 0.1,
    server_guarantees_replay: bool = False,
    jitter_fn: Callable[[float], float] = _jitter,
    clock: Callable[[], float] = time.monotonic,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> SubmitOrderOutcome:
    """Budget dispatches. The gateway must enforce each timeout and classify delivery.

    PY-NET-001. The server guarantee covers the same key, scope and frozen
    payload for the full retry window. Only a confirmed receipt clears doubt.
    """
    if type(max_attempts) is not int or max_attempts < 1:
        raise ValueError("max_attempts must be a positive integer")
    if (
        isinstance(per_call_timeout_seconds, bool)
        or not math.isfinite(per_call_timeout_seconds)
        or per_call_timeout_seconds <= 0
    ):
        raise ValueError("per-call timeout must be finite and positive")
    if (
        isinstance(backoff_seconds, bool)
        or not math.isfinite(backoff_seconds)
        or backoff_seconds < 0
    ):
        raise ValueError("backoff must be finite and non-negative")

    budget = DeadlineBudget.start(total_budget_seconds, clock=clock)
    key = req.idempotency_key
    replay_safe = (
        server_guarantees_replay is True
        and isinstance(key, str)
        and bool(key)
        and all("!" <= ch <= "~" for ch in key)
    )
    attempts = 0
    unknown = False
    reason = "attempt limit reached"
    while attempts < max_attempts:
        remaining = budget.remaining_seconds()
        if remaining <= 0:
            reason = "deadline reached"
            break
        attempts += 1
        try:
            receipt = gateway.submit(
                req, timeout_seconds=min(per_call_timeout_seconds, remaining)
            )
        except PermanentClientError:
            if not unknown:
                return SubmitOrderOutcome(
                    SubmitStatus.PERMANENT_FAILURE, attempts, reason="request rejected"
                )
            reason = "later rejection did not resolve prior write"
            break
        except GatewayReadTimeoutError:
            unknown = True
            if not replay_safe:
                reason = "no safe replay agreement"
                break
        except TransientGatewayError:
            pass  # This attempt was not applied. Do not reset prior uncertainty.
        else:
            if not receipt.strip():
                unknown = True
                reason = "missing authoritative receipt"
                break
            return SubmitOrderOutcome(
                SubmitStatus.SUCCEEDED, attempts, receipt_id=receipt
            )

        if attempts == max_attempts:
            break
        jitter = jitter_fn(backoff_seconds)
        delay = backoff_seconds + jitter
        if not math.isfinite(delay) or not 0 <= jitter <= backoff_seconds:
            reason = "invalid jitter or delay"
            break
        if budget.remaining_seconds() <= delay:
            reason = "insufficient budget for backoff"
            break
        if delay:
            sleep_fn(delay)

    status = (
        SubmitStatus.UNKNOWN_PENDING_RECONCILE
        if unknown
        else SubmitStatus.BUDGET_EXHAUSTED
    )
    return SubmitOrderOutcome(status, attempts, reason=reason)
