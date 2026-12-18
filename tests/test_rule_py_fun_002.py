"""Behavioral tests for PY-FUN-002 (closure late binding of loop variables)."""

from __future__ import annotations

from examples.patterns.core_patterns import (
    build_sku_dispatchers,
    build_sku_dispatchers_with_partial,
)
from fixtures.counterexamples.stage2_rule_gaps import (
    build_sku_dispatchers_late_binding,
)


def test_late_binding_counterexample_all_callbacks_read_last_sku() -> None:
    """All deferred closures capture the same loop cell and read the final SKU."""
    callbacks = build_sku_dispatchers_late_binding(["A001", "B002", "C003"])

    results = [fn(boxes) for fn, boxes in zip(callbacks, [1, 2, 3])]
    assert results == ["C003:1", "C003:2", "C003:3"]


def test_compliant_factory_captures_each_iteration_sku_independently() -> None:
    """Factory-bound closures preserve per-iteration SKUs across deferred invocations."""
    callbacks = build_sku_dispatchers(["A001", "B002", "C003"])

    # Invoke in forward, reverse, and repeated order with varied inputs
    assert [fn(boxes) for fn, boxes in zip(callbacks, [1, 2, 3])] == [
        "A001:1",
        "B002:2",
        "C003:3",
    ]
    assert callbacks[0](10) == "A001:10"
    assert callbacks[2](4) == "C003:4"
    assert callbacks[1](7) == "B002:7"


def test_compliant_partial_alternative_and_empty_input() -> None:
    """functools.partial binding also isolates per-iteration SKUs cleanly."""
    partial_callbacks = build_sku_dispatchers_with_partial(["SKU-X", "SKU-Y"])
    assert [fn(boxes) for fn, boxes in zip(partial_callbacks, [5, 8])] == [
        "SKU-X:5",
        "SKU-Y:8",
    ]
    assert build_sku_dispatchers([]) == []
    assert build_sku_dispatchers_with_partial([]) == []
