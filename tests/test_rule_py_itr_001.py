"""Behavioral tests for PY-ITR-001 (single-pass iterator consumption)."""

from __future__ import annotations

from collections.abc import Iterator

from examples.patterns.core_patterns import count_and_collect_valid_skus
from fixtures.counterexamples.stage2_rule_gaps import (
    count_then_collect_exhausts_iterator,
)


def _iter_skus(items: list[str]) -> Iterator[str]:
    yield from items


def test_counterexample_silently_drops_records_when_given_single_pass_iterator() -> (
    None
):
    """Two passes work on a list, but drain a generator leaving zero valid SKUs."""
    raw = ["A001", "   ", "B002"]

    # Reusable sequence masks the bug
    assert count_then_collect_exhausts_iterator(raw) == (3, ["A001", "B002"])

    # Single-pass iterator gets exhausted during the counting pass
    total, collected = count_then_collect_exhausts_iterator(_iter_skus(raw))
    assert total == 3
    assert collected == []


def test_compliant_single_pass_handles_generator_and_sequence_identically() -> None:
    """Single-pass aggregation produces identical results for lists and iterators."""
    raw = [" A001 ", "", "   ", "B002\n", "C003"]

    from_list = count_and_collect_valid_skus(raw)
    from_gen = count_and_collect_valid_skus(_iter_skus(raw))
    from_expr = count_and_collect_valid_skus(item for item in raw)

    expected = (5, ["A001", "B002", "C003"])
    assert from_list == expected
    assert from_gen == expected
    assert from_expr == expected


def test_compliant_single_pass_handles_empty_and_blank_iterators() -> None:
    """Empty and whitespace-only single-pass iterators behave deterministically."""
    assert count_and_collect_valid_skus(_iter_skus([])) == (0, [])
    assert count_and_collect_valid_skus(_iter_skus(["", "  \t "])) == (2, [])
