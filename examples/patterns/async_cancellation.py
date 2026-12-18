"""Compliant async cancellation cleanup and propagation example for PY-ASY-001."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field


@dataclass(slots=True)
class ResourceTracker:
    """Deterministic tracker recording resource acquisition, cancellation, and release."""

    active_slots: int = 0
    events: list[str] = field(default_factory=list)

    def acquire(self, owner: str) -> None:
        self.active_slots += 1
        self.events.append(f"acquire:{owner}")

    def release(self, owner: str) -> None:
        self.active_slots -= 1
        self.events.append(f"release:{owner}")


async def run_cancellable_batch_step(
    step_id: str,
    tracker: ResourceTracker,
    started_event: asyncio.Event,
    release_event: asyncio.Event,
) -> str:
    """Acquire a tracked slot, wait deterministically, clean up, and propagate cancel.

    Ref: PY-ASY-001. Signals ``started_event`` once actively waiting on
    ``release_event``, releases the resource in ``finally``, and re-raises
    ``asyncio.CancelledError`` so callers and ``TaskGroup`` observe cancellation.
    """
    tracker.acquire(step_id)
    try:
        started_event.set()
        await release_event.wait()
        tracker.events.append(f"complete:{step_id}")
        return f"done:{step_id}"
    except asyncio.CancelledError:
        tracker.events.append(f"cancelled:{step_id}")
        raise
    finally:
        tracker.release(step_id)
