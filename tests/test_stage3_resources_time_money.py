"""Behavioral tests for Stage 3 exception, resource, I/O, time, and money rules.

Covers PY-EXC-002, PY-RES-001, PY-FIO-001, PY-TIM-001, PY-NUM-001, and audit item B1.
"""

from __future__ import annotations

import io
from datetime import UTC
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

from examples.patterns.resources_and_io import (
    count_non_empty_lines_owned,
    parse_box_count_safe_errors,
    read_utf8_lines_strict,
    write_text_atomic_utf8,
)
from examples.patterns.time_and_money import (
    DeadlineBudget,
    calculate_tax_aggregate,
    calculate_tax_per_line,
    from_epoch_seconds_utc,
    parse_decimal_amount,
    utc_now,
)
from fixtures.counterexamples.stage3_patterns import (
    calculate_tax_with_float_bug,
    compute_remaining_with_wall_clock_bug,
    count_lines_closes_borrowed_stream,
    parse_boxes_swallowing_all_exceptions,
    read_utf8_ignoring_errors_bug,
)
from fixtures.violations.bare_except import parse_boxes_bare_except_violation
from fixtures.violations.naive_time import naive_local_timestamp_bug


def test_py_exc_002_narrow_except_propagates_control_signals() -> None:
    """PY-EXC-002: Narrow ValueError handler handles bad text while bare/BaseException swallows signals."""
    assert parse_box_count_safe_errors(" 12 ") == 12
    assert parse_box_count_safe_errors("0") is None
    assert parse_box_count_safe_errors("abc") is None

    # Counterexample silently swallows KeyboardInterrupt!
    assert parse_boxes_swallowing_all_exceptions("INTERRUPT") == 0
    # Static Ruff E722 violation fixture
    assert parse_boxes_bare_except_violation("bad") == 0


def test_py_res_001_exit_stack_preserves_borrowed_stream_and_closes_owned_file(
    tmp_path: Path,
) -> None:
    """PY-RES-001: Owned Path files close even on error; borrowed streams stay open."""
    sample_file = tmp_path / "lines.txt"
    sample_file.write_text("A001\n\nB002\n", encoding="utf-8")
    assert count_non_empty_lines_owned(sample_file) == 2

    corrupt_file = tmp_path / "corrupt.txt"
    corrupt_file.write_text("A001\nCORRUPT_TRIGGER\nB002\n", encoding="utf-8")
    with pytest.raises(ValueError, match="corrupt sentinel"):
        count_non_empty_lines_owned(corrupt_file)
    # On Windows, unlinking immediately confirms the file handle was deterministically closed
    corrupt_file.unlink()
    assert not corrupt_file.exists()

    borrowed = io.StringIO("A001\nCORRUPT_TRIGGER\nB002\n")
    with pytest.raises(ValueError, match="corrupt sentinel"):
        count_non_empty_lines_owned(borrowed)
    assert borrowed.closed is False
    assert borrowed.readline().strip() == "B002"

    # Counterexample violates ownership by closing caller's stream
    victim = io.StringIO("A001\nB002\n")
    assert count_lines_closes_borrowed_stream(victim) == 2
    assert victim.closed is True


def test_py_fio_001_explicit_utf8_strict_and_atomic_replace(tmp_path: Path) -> None:
    """PY-FIO-001: Strict UTF-8 rejects corrupt bytes; atomic replace writes LF without leftovers."""
    target = tmp_path / "目录" / "orders.txt"
    write_text_atomic_utf8(target, "补货单-A001\r\n补货单-📦\n")
    raw_bytes = target.read_bytes()
    assert b"\r\n" not in raw_bytes
    assert not raw_bytes.startswith(b"\xef\xbb\xbf")
    assert read_utf8_lines_strict(target) == ["补货单-A001", "补货单-📦"]
    # Ensure no leftover .tmp files remain in target directory
    assert [p.name for p in target.parent.iterdir()] == ["orders.txt"]

    bad_utf8 = tmp_path / "corrupt.bin"
    bad_utf8.write_bytes(b"ok\xff\xfeend")
    with pytest.raises(UnicodeDecodeError):
        read_utf8_lines_strict(bad_utf8)
    # Counterexample silently corrupts data with errors='ignore'
    assert read_utf8_ignoring_errors_bug(bad_utf8) == "okend"


def test_py_tim_001_utc_aware_datetime_and_monotonic_deadline_budget() -> None:
    """PY-TIM-001 & B1: UTC-aware datetime.now(UTC) / fromtimestamp(ts, tz=UTC) and monotonic budget."""
    now = utc_now()
    assert now.tzinfo is UTC
    assert now.utcoffset() is not None

    epoch_dt = from_epoch_seconds_utc(1_700_000_000)
    assert epoch_dt.tzinfo is UTC
    assert epoch_dt.isoformat() == "2023-11-14T22:13:20+00:00"

    with pytest.raises(ValueError):
        from_epoch_seconds_utc(True)

    # Counterexample returns naive datetime without tzinfo
    assert naive_local_timestamp_bug().tzinfo is None

    # Deterministic injectable monotonic clock for deadline budget
    now_mono = [100.0]
    budget = DeadlineBudget.start(5.0, clock=lambda: now_mono[0])
    assert budget.remaining_seconds() == 5.0
    assert budget.is_expired() is False
    now_mono[0] = 103.5
    assert budget.remaining_seconds() == 1.5
    now_mono[0] = 105.0
    assert budget.is_expired() is True
    assert budget.remaining_seconds() == 0.0

    # Counterexample: wall-clock NTP backward jump of 60s inflates a 5s timeout to 65s
    assert compute_remaining_with_wall_clock_bug(1000.0, 5.0, 940.0) == 65.0


def test_py_num_001_decimal_rounding_policies_and_float_rejection() -> None:
    """PY-NUM-001 & B1: 3 x 10.08 @ 7% HALF_UP yields 2.13 per-line vs 2.12 aggregate."""
    lines_diff = (Decimal("10.08"), Decimal("10.08"), Decimal("10.08"))
    rate = Decimal("0.07")

    per_line = calculate_tax_per_line(lines_diff, rate, rounding=ROUND_HALF_UP)
    aggregate = calculate_tax_aggregate(lines_diff, rate, rounding=ROUND_HALF_UP)
    assert per_line == Decimal("2.13")
    assert aggregate == Decimal("2.12")
    assert per_line - aggregate == Decimal("0.01")

    # Control case (10.01): both policies happen to match at 2.10
    lines_same = (Decimal("10.01"), Decimal("10.01"), Decimal("10.01"))
    assert calculate_tax_per_line(lines_same, rate, rounding=ROUND_HALF_UP) == Decimal(
        "2.10"
    )
    assert calculate_tax_aggregate(lines_same, rate, rounding=ROUND_HALF_UP) == Decimal(
        "2.10"
    )

    assert parse_decimal_amount("19.90") == Decimal("19.90")
    assert parse_decimal_amount(10) == Decimal("10")
    with pytest.raises(TypeError):
        parse_decimal_amount(0.1)
    with pytest.raises(TypeError):
        parse_decimal_amount(True)
    with pytest.raises(ValueError):
        parse_decimal_amount("NaN")

    # Floats anywhere in the tax entry points are a clear TypeError,
    # not an AttributeError from calling .is_finite() on a float.
    for tax in (calculate_tax_per_line, calculate_tax_aggregate):
        with pytest.raises(TypeError):
            tax([10.08], rate)  # type: ignore[list-item]
        with pytest.raises(TypeError):
            tax(lines_diff, 0.07)  # type: ignore[arg-type]
        with pytest.raises(TypeError):
            tax(lines_diff, rate, quantum=0.01)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            tax([Decimal("-1")], rate)

    # Contrast binary float counterexample: exhibits classic IEEE 754 representation drift
    float_total = calculate_tax_with_float_bug([10.08, 10.08, 10.08], 0.07)
    assert abs(float_total - 2.13) < 1e-9
    assert (0.1 + 0.2) != 0.3


def test_nonfinite_timing_and_tax_parameters() -> None:
    def exercise(value: str) -> None:
        bad = float(value)
        with pytest.raises(ValueError):
            DeadlineBudget.start(bad, clock=lambda: 0)
        with pytest.raises(ValueError):
            DeadlineBudget.start(1, clock=lambda: bad)
        with pytest.raises(ValueError):
            DeadlineBudget(1, lambda: bad).remaining_seconds()
        with pytest.raises(ValueError):
            DeadlineBudget(1, lambda: bad).is_expired()
        with pytest.raises(ValueError):
            from_epoch_seconds_utc(bad)
        for tax in (calculate_tax_per_line, calculate_tax_aggregate):
            with pytest.raises(ValueError):
                tax([], Decimal(value))
            for quantum in (Decimal(value), Decimal(0), Decimal(-1)):
                with pytest.raises(ValueError):
                    tax([], Decimal("0.1"), quantum=quantum)
            assert tax([Decimal(1)], Decimal("-0.07")) == Decimal("-0.07")

    for value in ("NaN", "Infinity", "-Infinity"):
        exercise(value)
