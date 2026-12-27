"""Compliant UTC datetime, monotonic deadline, and Decimal monetary rounding patterns.

Covers PY-TIM-001, PY-NUM-001, and Stage 2 audit item B1.
"""

from __future__ import annotations

import math
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENT = Decimal("0.01")


def utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp.

    Ref: PY-TIM-001. Uses ``datetime.now(UTC)`` (available since Python 3.11)
    instead of deprecated ``datetime.utcnow()`` or naive ``datetime.now()``.
    """
    return datetime.now(UTC)


def from_epoch_seconds_utc(timestamp_seconds: float | int) -> datetime:
    """Convert a POSIX timestamp in seconds into a timezone-aware UTC ``datetime``.

    Ref: PY-TIM-001. Uses ``datetime.fromtimestamp(ts, tz=UTC)`` instead of
    deprecated naive ``datetime.utcfromtimestamp()``.
    """
    if isinstance(timestamp_seconds, bool) or not math.isfinite(timestamp_seconds):
        raise ValueError("timestamp_seconds must be finite and non-boolean")
    return datetime.fromtimestamp(timestamp_seconds, tz=UTC)


@dataclass(frozen=True, slots=True)
class DeadlineBudget:
    """Monotonic-clock timeout budget immune to wall-clock NTP jumps.

    Ref: PY-TIM-001. Tracks deadlines via ``time.monotonic`` (injectable for
    deterministic tests) rather than ``time.time()`` or ``datetime.now()``.
    """

    deadline_monotonic: float
    clock: Callable[[], float] = time.monotonic

    def __post_init__(self) -> None:
        if not math.isfinite(self.deadline_monotonic):
            raise ValueError("deadline must be finite")

    @classmethod
    def start(
        cls,
        timeout_seconds: float,
        *,
        clock: Callable[[], float] = time.monotonic,
    ) -> DeadlineBudget:
        if (
            isinstance(timeout_seconds, bool)
            or not math.isfinite(timeout_seconds)
            or timeout_seconds <= 0
        ):
            raise ValueError("timeout_seconds must be positive")
        return cls(deadline_monotonic=clock() + timeout_seconds, clock=clock)

    def remaining_seconds(self) -> float:
        remaining = self.deadline_monotonic - self.clock()
        if not math.isfinite(remaining):
            raise ValueError("non-finite clock or interval")
        return max(0.0, remaining)

    def is_expired(self) -> bool:
        return self.remaining_seconds() == 0


def parse_decimal_amount(raw: object) -> Decimal:
    """Parse a finite decimal amount while explicitly rejecting binary ``float`` inputs.

    Ref: PY-NUM-001. Prevents IEEE 754 binary float drift (such as ``0.1 + 0.2``)
    and rejects non-finite ``NaN`` / ``Infinity`` values.
    """
    if isinstance(raw, bool) or not isinstance(raw, (Decimal, int, str)):
        raise TypeError(
            "monetary amount must be Decimal, int, or decimal str (not float/bool)"
        )
    try:
        amount = raw if isinstance(raw, Decimal) else Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError(f"invalid decimal amount: {raw!r}") from exc
    if not amount.is_finite():
        raise ValueError("monetary amount must be finite")
    return amount


def _validate_tax_parameters(rate: Decimal, quantum: Decimal, rounding: str) -> None:
    if not isinstance(rate, Decimal) or not isinstance(quantum, Decimal):
        raise TypeError(
            "tax rate and quantum must be Decimal; parse amounts with "
            "parse_decimal_amount instead of passing float"
        )
    if not rate.is_finite():
        raise ValueError("tax rate must be finite")
    if not quantum.is_finite() or quantum <= 0:
        raise ValueError("quantum must be finite and positive")
    # Validate the rounding mode even for an empty batch.
    Decimal(0).quantize(quantum, rounding=rounding)


def calculate_tax_per_line(
    line_amounts: Sequence[Decimal],
    tax_rate: Decimal,
    *,
    quantum: Decimal = CENT,
    rounding: str = ROUND_HALF_UP,
) -> Decimal:
    """Calculate tax by rounding each line item first, then summing rounded taxes.

    Ref: PY-NUM-001. With three lines of ``Decimal("10.08")`` at ``Decimal("0.07")``
    using ``ROUND_HALF_UP``, each line rounds ``0.7056 -> 0.71`` for a total of
    ``Decimal("2.13")``. The choice between per-line and aggregate rounding is a
    financial contract decision, not a technical default. Negative line
    amounts are rejected: refunds and reversals go through their own
    documents, not a negative tax base.
    """
    _validate_tax_parameters(tax_rate, quantum, rounding)
    total = Decimal("0.00")
    for amount in line_amounts:
        if not isinstance(amount, Decimal):
            raise TypeError(
                "line amount must be Decimal; parse it with "
                "parse_decimal_amount instead of passing float"
            )
        if not amount.is_finite() or amount < 0:
            raise ValueError("line amount must be a finite non-negative Decimal")
        line_tax = (amount * tax_rate).quantize(quantum, rounding=rounding)
        total += line_tax
    return total


def calculate_tax_aggregate(
    line_amounts: Sequence[Decimal],
    tax_rate: Decimal,
    *,
    quantum: Decimal = CENT,
    rounding: str = ROUND_HALF_UP,
) -> Decimal:
    """Calculate tax by summing line bases first, then rounding once at the total.

    Ref: PY-NUM-001. With three lines of ``Decimal("10.08")`` at ``Decimal("0.07")``
    using ``ROUND_HALF_UP``, ``30.24 * 0.07 = 2.1168`` rounds to ``Decimal("2.12")``,
    differing by ``0.01`` from per-line rounding.
    """
    _validate_tax_parameters(tax_rate, quantum, rounding)
    base_total = Decimal("0.00")
    for amount in line_amounts:
        if not isinstance(amount, Decimal):
            raise TypeError(
                "line amount must be Decimal; parse it with "
                "parse_decimal_amount instead of passing float"
            )
        if not amount.is_finite() or amount < 0:
            raise ValueError("line amount must be a finite non-negative Decimal")
        base_total += amount
    return (base_total * tax_rate).quantize(quantum, rounding=rounding)
