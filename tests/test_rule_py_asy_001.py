"""Behavioral tests for PY-ASY-001 (async task cancellation cleanup & propagation)."""

from __future__ import annotations

import asyncio

import pytest

from examples.patterns.async_cancellation import (
    ResourceTracker,
    run_cancellable_batch_step,
)
from fixtures.counterexamples.stage2_rule_gaps import run_swallowing_cancellation


def test_compliant_cancellation_runs_cleanup_and_propagates_cancelled_error() -> None:
    """Cancelling an actively waiting task releases resources and keeps cancelled state."""

    async def _scenario() -> None:
        tracker = ResourceTracker()
        started = asyncio.Event()
        release = asyncio.Event()

        task = asyncio.create_task(
            run_cancellable_batch_step("step-1", tracker, started, release)
        )
        # Deterministic handshake: wait until the task has acquired its slot and paused
        await started.wait()
        assert tracker.active_slots == 1

        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

        assert task.cancelled() is True
        assert tracker.active_slots == 0
        assert tracker.events == [
            "acquire:step-1",
            "cancelled:step-1",
            "release:step-1",
        ]

    asyncio.run(_scenario())


def test_compliant_task_group_cancels_sibling_cleanly_on_error() -> None:
    """TaskGroup cancellation cleanly unwinds sibling tasks without leaking slots."""

    async def _scenario() -> None:
        tracker = ResourceTracker()
        started = asyncio.Event()
        release = asyncio.Event()

        async def _failing_peer() -> None:
            await started.wait()
            raise RuntimeError("peer step failed")

        with pytest.raises(ExceptionGroup) as eg_info:
            async with asyncio.TaskGroup() as group:
                worker = group.create_task(
                    run_cancellable_batch_step("peer-waiter", tracker, started, release)
                )
                group.create_task(_failing_peer())

        assert len(eg_info.value.exceptions) == 1
        assert isinstance(eg_info.value.exceptions[0], RuntimeError)
        assert worker.cancelled() is True
        assert tracker.active_slots == 0
        assert tracker.events == [
            "acquire:peer-waiter",
            "cancelled:peer-waiter",
            "release:peer-waiter",
        ]

    asyncio.run(_scenario())


def test_compliant_normal_completion_path_succeeds_and_releases_slot() -> None:
    """Normal uncancelled execution returns expected result and releases slot."""

    async def _scenario() -> None:
        tracker = ResourceTracker()
        started = asyncio.Event()
        release = asyncio.Event()

        task = asyncio.create_task(
            run_cancellable_batch_step("step-ok", tracker, started, release)
        )
        await started.wait()
        assert tracker.active_slots == 1

        release.set()
        result = await task
        assert result == "done:step-ok"
        assert task.cancelled() is False
        assert tracker.active_slots == 0
        assert tracker.events == [
            "acquire:step-ok",
            "complete:step-ok",
            "release:step-ok",
        ]

    asyncio.run(_scenario())


def test_counterexample_swallowing_cancellation_hides_cancelled_state() -> None:
    """Swallowing CancelledError makes a cancelled task appear normally completed."""

    async def _scenario() -> None:
        tracker = ResourceTracker()
        started = asyncio.Event()
        release = asyncio.Event()

        task = asyncio.create_task(
            run_swallowing_cancellation("step-bad", tracker, started, release)
        )
        await started.wait()

        task.cancel()
        result = await task
        assert result == "swallowed:step-bad"
        assert task.cancelled() is False
        assert tracker.active_slots == 0
        assert tracker.events == [
            "acquire:step-bad",
            "swallowed:step-bad",
            "release:step-bad",
        ]

    asyncio.run(_scenario())


def test_a3_swallowing_cancellation_inside_task_group_still_exits_but_distorts_state() -> (
    None
):
    """A3: Swallowing cancellation inside TaskGroup still exits with ExceptionGroup, but masks cancelled state."""

    async def _scenario() -> None:
        tracker = ResourceTracker()
        started = asyncio.Event()
        release = asyncio.Event()

        async def _failing_peer() -> None:
            await started.wait()
            raise ValueError("peer boom")

        async with asyncio.timeout(5.0):
            with pytest.raises(ExceptionGroup) as eg_info:
                async with asyncio.TaskGroup() as group:
                    swallower = group.create_task(
                        run_swallowing_cancellation("S", tracker, started, release)
                    )
                    group.create_task(_failing_peer())

        assert len(eg_info.value.exceptions) == 1
        assert isinstance(eg_info.value.exceptions[0], ValueError)
        # TaskGroup converged, yet swallower falsely reports normal completion
        assert swallower.cancelled() is False
        assert swallower.result() == "swallowed:S"
        assert tracker.active_slots == 0

    asyncio.run(_scenario())


def test_a3_cancelling_single_task_in_task_group_lets_sibling_finish() -> None:
    """A3: Cancelling one child task inside TaskGroup does not cancel healthy siblings."""

    async def _scenario() -> None:
        tracker = ResourceTracker()
        started_a = asyncio.Event()
        release_a = asyncio.Event()
        started_b = asyncio.Event()
        release_b = asyncio.Event()

        async with asyncio.timeout(5.0):
            async with asyncio.TaskGroup() as group:
                task_a = group.create_task(
                    run_cancellable_batch_step("A", tracker, started_a, release_a)
                )
                task_b = group.create_task(
                    run_cancellable_batch_step("B", tracker, started_b, release_b)
                )
                await started_a.wait()
                await started_b.wait()
                task_a.cancel()
                release_b.set()

        assert task_a.cancelled() is True
        assert task_b.cancelled() is False
        assert task_b.result() == "done:B"
        assert tracker.active_slots == 0

    asyncio.run(_scenario())


def test_a3_swallowing_cancellation_distorts_asyncio_timeout_contract() -> None:
    """A3: Swallowing CancelledError inside asyncio.timeout(0) prevents TimeoutError from surfacing."""

    async def _scenario() -> None:
        tracker = ResourceTracker()
        started = asyncio.Event()
        release = asyncio.Event()

        async def _timeout_driver() -> str:
            async with asyncio.timeout(None) as cm:
                task = asyncio.create_task(
                    run_swallowing_cancellation("T", tracker, started, release)
                )
                await started.wait()
                # Deterministically expire the timeout immediately without sleeping
                cm.reschedule(asyncio.get_running_loop().time())
                return await task

        # Timeout fired and sent CancelledError, yet the caller receives a fallback value
        # instead of TimeoutError because the inner coroutine swallowed cancellation.
        async with asyncio.timeout(5.0):
            outcome = await _timeout_driver()
        assert outcome == "swallowed:T"
        assert tracker.active_slots == 0

    asyncio.run(_scenario())


def test_timeout_cancels_started_child_releases_slot_and_allows_reuse() -> None:
    async def scenario() -> None:
        tracker = ResourceTracker()
        started, finish = asyncio.Event(), asyncio.Event()
        child = asyncio.create_task(
            run_cancellable_batch_step("slow", tracker, started, finish)
        )
        async with asyncio.timeout(5):
            await started.wait()
            assert tracker.active_slots == 1
            with pytest.raises(TimeoutError):
                async with asyncio.timeout_at(asyncio.get_running_loop().time()):
                    await child
            assert child.cancelled()
            assert tracker.events == ["acquire:slow", "cancelled:slow", "release:slow"]
            assert tracker.active_slots == 0
            finish.set()
            result = await run_cancellable_batch_step("next", tracker, started, finish)
            assert result == "done:next"
            assert tracker.active_slots == 0
            assert tracker.events[-1] == "release:next"

    asyncio.run(scenario())
