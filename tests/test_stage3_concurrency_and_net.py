"""Behavioral tests for Stage 3 concurrency, async backpressure, and outbound retry rules.

Covers PY-CON-001 (B3), PY-ASY-002 (A3), and PY-NET-001.
"""

from __future__ import annotations

import asyncio
import sys
import sysconfig
import threading
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor

import pytest

from examples.patterns.concurrency_and_net import (
    BoundedInventoryCounter,
    GatewayReadTimeoutError,
    PermanentClientError,
    SubmitOrderRequest,
    SubmitStatus,
    TransientGatewayError,
    run_bounded_async_batch,
    submit_order_with_policy,
)
from fixtures.counterexamples.stage3_patterns import (
    UnsafeBoundedInventoryCounter,
    blind_retry_on_read_timeout_bug,
    run_unbounded_task_fanout,
)


def test_py_con_001_locked_counter_enforces_cap_while_interleaved_unlocked_overshoots() -> (
    None
):
    """PY-CON-001 & B3: Deterministic Barrier interleaving exposes unlocked cap breach vs locked invariant."""
    # Deterministic interleaving on unlocked counter: two threads both read 0 <= 5,
    # both write 4, yet both report True while losing an update (final=4 != 8).
    unsafe = UnsafeBoundedInventoryCounter(max_boxes=5)
    barrier = threading.Barrier(2)
    unsafe_results: list[bool] = []
    report_lock = threading.Lock()

    def _unsafe_worker() -> None:
        accepted = unsafe.try_reserve_interleaved(4, barrier)
        with report_lock:
            unsafe_results.append(accepted)

    t1 = threading.Thread(target=_unsafe_worker)
    t2 = threading.Thread(target=_unsafe_worker)
    t1.start()
    t2.start()
    t1.join(timeout=5.0)
    t2.join(timeout=5.0)
    assert not t1.is_alive() and not t2.is_alive()
    assert unsafe_results == [
        True,
        True,
    ]  # Both believed 4 boxes reserved (total 8 > 5)!
    assert unsafe.reserved_boxes == 4  # Lost update!

    # Compliant locked counter: start barrier synchronizes concurrent entry;
    # exactly ONE of two 4-box reservations can succeed within cap=5.
    safe = BoundedInventoryCounter(max_boxes=5)
    start_barrier = threading.Barrier(2)
    safe_results: list[bool] = []
    res_lock = threading.Lock()

    def _safe_worker() -> None:
        start_barrier.wait(timeout=5.0)
        ok = safe.try_reserve(4)
        with res_lock:
            safe_results.append(ok)

    s1 = threading.Thread(target=_safe_worker)
    s2 = threading.Thread(target=_safe_worker)
    s1.start()
    s2.start()
    s1.join(timeout=5.0)
    s2.join(timeout=5.0)
    assert not s1.is_alive() and not s2.is_alive()
    assert sorted(safe_results) == [False, True]
    assert safe.snapshot() == 4


def test_py_con_001_contended_reservations_match_independent_receipts() -> None:
    """Eight concurrent callers compete for fewer slots than requested."""
    workers, attempts, capacity = 8, 1000, 4001
    counter = BoundedInventoryCounter(capacity)
    start = threading.Barrier(workers, timeout=10)
    free_threaded = sysconfig.get_config_var("Py_GIL_DISABLED") == 1

    def reserve() -> int:
        start.wait()
        if free_threaded:
            assert getattr(sys, "_is_gil_enabled", lambda: True)() is False
        successes = sum(counter.try_reserve(1) for _ in range(attempts))
        if free_threaded:
            assert getattr(sys, "_is_gil_enabled", lambda: True)() is False
        return successes

    with ThreadPoolExecutor(max_workers=workers) as pool:
        receipts = [pool.submit(reserve) for _ in range(workers)]
        assert sum(result.result(timeout=20) for result in receipts) == capacity
    assert counter.snapshot() == capacity
    assert not counter.try_reserve(1)
    assert counter.snapshot() == capacity


def test_py_asy_002_bounded_worker_queue_limits_both_concurrency_and_task_count() -> (
    None
):
    """PY-ASY-002 & A3: Fixed worker pool bounds BOTH active concurrency and created tasks."""

    async def _scenario() -> None:
        items = [f"SKU-{i:03d}" for i in range(12)]
        step_gate = asyncio.Event()

        saturated = asyncio.Event()
        workers: set[asyncio.Task[object]] = set()
        pulled: list[str] = []
        before = asyncio.all_tasks()

        def source() -> Iterator[str]:
            for item in items:
                pulled.append(item)
                if len(pulled) == 8:
                    saturated.set()
                yield item

        async def _worker(item: str) -> str:
            task = asyncio.current_task()
            assert task is not None
            workers.add(task)
            await step_gate.wait()
            if item == items[0]:
                await asyncio.sleep(0)
            return f"ok:{item}"

        async with asyncio.timeout(5.0):
            batch = asyncio.create_task(
                run_bounded_async_batch(
                    source(), _worker, max_concurrency=3, queue_maxsize=4
                )
            )
            await saturated.wait()
            # Three blocked consumers, four queued items, one blocked put.
            assert len(workers) == 3
            assert len(asyncio.all_tasks() - before - {batch}) == 4
            assert pulled == items[:8]
            step_gate.set()
            metrics = await batch
            assert len(workers) == metrics.worker_task_count == 3
            assert all(task.done() for task in workers)
            assert asyncio.all_tasks() == before
            assert metrics.peak_active_workers == 3
            assert metrics.results == tuple(f"ok:{x}" for x in items)
            unbounded_res, created_count = await run_unbounded_task_fanout(
                items, _worker, max_concurrency=3
            )
            assert unbounded_res == metrics.results and created_count == 12
            empty = await run_bounded_async_batch(
                [], _worker, max_concurrency=1, queue_maxsize=1
            )
            assert empty.results == () and empty.peak_active_workers == 0

    asyncio.run(_scenario())


def test_py_asy_002_cancel_or_fault_drains_pool() -> None:
    async def scenario() -> None:
        before = asyncio.all_tasks()

        async def cancel_one(item: str) -> str:
            if item == "1":
                raise asyncio.CancelledError
            return item

        for count in (2, 4):
            with pytest.raises(asyncio.CancelledError):
                await run_bounded_async_batch(
                    map(str, range(count)),
                    cancel_one,
                    max_concurrency=1,
                    queue_maxsize=1,
                )
            assert asyncio.all_tasks() == before

        async def exercise(action: str) -> None:
            ready = asyncio.Event()
            gate = asyncio.Event()
            active: list[asyncio.Task[object]] = []
            finished: set[str] = set()

            async def block(item: str) -> str:
                task = asyncio.current_task()
                assert task is not None
                active.append(task)
                if len(active) == 2:
                    ready.set()
                try:
                    if action == "fault" and item == "0":
                        await ready.wait()
                        raise ValueError("ordinary failure")
                    await gate.wait()
                    return item
                finally:
                    finished.add(item)

            batch = asyncio.create_task(
                run_bounded_async_batch(
                    map(str, range(10)), block, max_concurrency=2, queue_maxsize=1
                )
            )
            await ready.wait()
            if action == "fault":
                with pytest.raises(ExceptionGroup) as caught:
                    await batch
                assert len(caught.value.exceptions) == 1
                assert isinstance(caught.value.exceptions[0], ValueError)
            else:
                (batch if action == "outer" else active[0]).cancel()
                with pytest.raises(asyncio.CancelledError):
                    await batch
                assert batch.cancelled()
            assert finished == {"0", "1"}
            assert asyncio.all_tasks() == before

        for action in ("outer", "consumer", "fault"):
            await exercise(action)

    async def guarded() -> None:
        await asyncio.wait_for(scenario(), timeout=5)

    asyncio.run(guarded())


def test_gather_returns_distinct_failure_and_control_results() -> None:
    async def result(i: int) -> int:
        if i == 1:
            raise ValueError
        if i == 2:
            raise asyncio.CancelledError
        return i

    async def scenario() -> None:
        outcomes = await asyncio.gather(
            *(result(i) for i in range(3)), return_exceptions=True
        )
        assert outcomes[0] == 0
        assert isinstance(outcomes[1], ValueError) and isinstance(
            outcomes[1], Exception
        )
        assert isinstance(outcomes[2], asyncio.CancelledError) and not isinstance(
            outcomes[2], Exception
        )

    asyncio.run(scenario())


def test_py_net_001_timeout_budget_and_non_idempotent_read_timeout_guard() -> None:
    """PY-NET-001: Respects monotonic budget, skips 4xx retry, forbids blind non-idempotent timeout retry."""

    class _ScriptedGateway:
        def __init__(self, outcomes: list[str | Exception]) -> None:
            self._outcomes = list(outcomes)
            self.seen_timeouts: list[float] = []

        def submit(self, req: SubmitOrderRequest, *, timeout_seconds: float) -> str:
            del req
            self.seen_timeouts.append(timeout_seconds)
            action = self._outcomes.pop(0)
            if isinstance(action, Exception):
                raise action
            return action

    # 1. Non-idempotent write + ReadTimeout -> MUST NOT retry (returns UNKNOWN_PENDING_RECONCILE)
    gw_non_idem = _ScriptedGateway(
        [GatewayReadTimeoutError("timeout"), "RCPT-DUPLICATE"]
    )
    req_no_key = SubmitOrderRequest(order_no="ORD-1", boxes=3, idempotency_key=None)
    outcome = submit_order_with_policy(
        gw_non_idem,
        req_no_key,
        per_call_timeout_seconds=2.0,
        total_budget_seconds=10.0,
        max_attempts=3,
    )
    assert outcome.status is SubmitStatus.UNKNOWN_PENDING_RECONCILE
    assert outcome.attempts == 1
    assert gw_non_idem.seen_timeouts == [2.0]

    # Counterexample blindly retries non-idempotent write after timeout -> duplicate attempt!
    gw_bad = _ScriptedGateway([GatewayReadTimeoutError("timeout"), "RCPT-DUP"])
    assert blind_retry_on_read_timeout_bug(gw_bad, req_no_key) == 2

    # 2. Idempotent write + ReadTimeout -> retries with same key and succeeds within budget
    now = [100.0]

    def _fake_clock() -> float:
        return now[0]

    def _fake_sleep(seconds: float) -> None:
        now[0] += seconds

    gw_idem = _ScriptedGateway([GatewayReadTimeoutError("timeout"), "RCPT-OK-1"])
    req_with_key = SubmitOrderRequest(
        order_no="ORD-2", boxes=3, idempotency_key="idem-ord-2"
    )
    ok_out = submit_order_with_policy(
        gw_idem,
        req_with_key,
        server_guarantees_replay=True,
        per_call_timeout_seconds=3.0,
        total_budget_seconds=5.0,
        max_attempts=3,
        backoff_seconds=1.0,
        clock=_fake_clock,
        sleep_fn=_fake_sleep,
    )
    assert ok_out.status is SubmitStatus.SUCCEEDED
    assert ok_out.receipt_id == "RCPT-OK-1"
    assert ok_out.attempts == 2
    assert gw_idem.seen_timeouts == [3.0, 3.0]

    # 3. Permanent 4xx -> zero retries
    gw_400 = _ScriptedGateway([PermanentClientError("400 bad request")])
    perm_out = submit_order_with_policy(
        gw_400,
        req_with_key,
        per_call_timeout_seconds=2.0,
        total_budget_seconds=10.0,
    )
    assert perm_out.status is SubmitStatus.PERMANENT_FAILURE
    assert perm_out.attempts == 1

    # 4. Budget exhaustion caps final attempt timeout and aborts when backoff exceeds remaining
    now2 = [50.0]

    def _clock_advancing() -> float:
        return now2[0]

    class _SlowTransientGateway:
        def __init__(self) -> None:
            self.seen_timeouts: list[float] = []

        def submit(self, req: SubmitOrderRequest, *, timeout_seconds: float) -> str:
            del req
            self.seen_timeouts.append(timeout_seconds)
            now2[0] += 4.5
            raise TransientGatewayError("connection refused before transmission")

    gw_budget = _SlowTransientGateway()
    budget_out = submit_order_with_policy(
        gw_budget,
        req_with_key,
        per_call_timeout_seconds=3.0,
        total_budget_seconds=5.0,
        max_attempts=3,
        backoff_seconds=1.0,
        clock=_clock_advancing,
        sleep_fn=lambda s: None,
    )
    assert budget_out.status is SubmitStatus.BUDGET_EXHAUSTED
    assert budget_out.attempts == 1
    assert gw_budget.seen_timeouts == [3.0]


def test_py_net_001_uncertainty_survives_later_failures() -> None:
    now = [0.0]
    waits: list[float] = []
    calls: list[tuple[SubmitOrderRequest, float]] = []

    class Gateway:
        second: Exception | str = "receipt"

        def submit(self, req: SubmitOrderRequest, *, timeout_seconds: float) -> str:
            calls.append((req, timeout_seconds))
            if len(calls) == 1:
                raise GatewayReadTimeoutError
            if isinstance(self.second, Exception):
                raise self.second
            return self.second

    gateway = Gateway()

    overrun = 0.0
    jitter_factor = 0.5

    def sleep(seconds: float) -> None:
        waits.append(seconds)
        now[0] += seconds + overrun

    def attempt(key: str | None, guaranteed: bool, delay: float) -> SubmitStatus:
        calls.clear()
        waits.clear()
        now[0] = 0
        request = SubmitOrderRequest("A", 5, key)
        out = submit_order_with_policy(
            gateway,
            request,
            per_call_timeout_seconds=1,
            total_budget_seconds=1,
            max_attempts=2,
            backoff_seconds=delay,
            jitter_fn=lambda base: base * jitter_factor,
            clock=lambda: now[0],
            sleep_fn=sleep,
            server_guarantees_replay=guaranteed,
        )
        assert out.attempts == len(calls)
        assert all(req is request for req, _ in calls)
        return out.status

    unknown = SubmitStatus.UNKNOWN_PENDING_RECONCILE
    for key in (None, "", "  ", "bad key"):
        assert attempt(key, True, 0.25) is unknown
        assert len(calls) == 1 and not waits
    assert attempt("k", False, 0.25) is unknown
    assert len(calls) == 1 and not waits
    assert attempt("k", True, 2) is unknown
    assert len(calls) == 1 and not waits
    for failure in (
        TransientGatewayError(),
        GatewayReadTimeoutError(),
        PermanentClientError(),
    ):
        gateway.second = failure
        assert attempt("k", True, 0.25) is unknown
        assert waits == [0.375]
        assert [v for _, v in calls] == [1, 0.625]
    gateway.second = "receipt"
    assert attempt("k", True, 0.25) is SubmitStatus.SUCCEEDED
    assert len(calls) == 2
    overrun = 1.0
    assert attempt("k", True, 0.25) is unknown
    assert len(calls) == 1 and waits == [0.375]
    overrun = 0.0
    for jitter_factor in (float("nan"), float("inf"), -1.0, 2.0):
        assert attempt("k", True, 0.25) is unknown
        assert len(calls) == 1 and not waits


def test_py_net_001_reject_invalid_policy_before_dispatch() -> None:
    class Never:
        def submit(self, req: SubmitOrderRequest, *, timeout_seconds: float) -> str:
            raise AssertionError("unexpected dispatch")

    for bad in (float("nan"), float("inf"), float("-inf"), -1.0):
        for timeout, budget, delay in (
            (bad, 1.0, 0.0),
            (1.0, bad, 0.0),
            (1.0, 1.0, bad),
        ):
            with pytest.raises(ValueError):
                submit_order_with_policy(
                    Never(),
                    SubmitOrderRequest("A", 1),
                    per_call_timeout_seconds=timeout,
                    total_budget_seconds=budget,
                    backoff_seconds=delay,
                )
    for count in (0, -1, True):
        with pytest.raises(ValueError):
            submit_order_with_policy(
                Never(),
                SubmitOrderRequest("A", 1),
                per_call_timeout_seconds=1,
                total_budget_seconds=1,
                max_attempts=count,
            )
