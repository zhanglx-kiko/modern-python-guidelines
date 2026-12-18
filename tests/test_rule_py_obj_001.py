"""Behavioral tests for PY-OBJ-001 (nested mutable object copy isolation)."""

from __future__ import annotations

from types import MappingProxyType

import pytest

from examples.patterns.core_patterns import (
    FrozenOrderLine,
    FrozenOrderSnapshot,
    OrderDraft,
    OrderLine,
    clone_order_draft_isolated,
)
from fixtures.counterexamples.stage2_rule_gaps import clone_order_draft_shallow


def _build_sample_draft() -> OrderDraft:
    return OrderDraft(
        order_no="ORD-100",
        lines=[
            OrderLine(sku="A001", boxes=3, tags=["standard"]),
            OrderLine(sku="B002", boxes=5, tags=["cold-chain"]),
        ],
        notes={"warehouse": "WH-EAST"},
    )


def test_shallow_copy_counterexample_mutates_original_order_lines_and_notes() -> None:
    """Shallow copy shares nested list, line objects, and notes dict."""
    original = _build_sample_draft()
    cloned = clone_order_draft_shallow(original, new_order_no="ORD-100-REV")

    assert cloned is not original
    assert cloned.order_no == "ORD-100-REV"
    assert original.order_no == "ORD-100"

    # Mutating nested mutable state on the shallow copy corrupts the original!
    cloned.lines[0].boxes = 99
    cloned.lines[0].tags.append("urgent")
    cloned.lines.append(OrderLine(sku="C003", boxes=2))
    cloned.notes["warehouse"] = "WH-WEST"

    assert original.lines is cloned.lines
    assert original.lines[0].boxes == 99
    assert original.lines[0].tags == ["standard", "urgent"]
    assert len(original.lines) == 3
    assert original.notes["warehouse"] == "WH-WEST"


def test_compliant_isolated_clone_preserves_original_nested_state() -> None:
    """Compliant isolated clone keeps lines, per-line tags, and notes independent."""
    original = _build_sample_draft()
    cloned = clone_order_draft_isolated(original, new_order_no="ORD-100-REV")

    assert cloned is not original
    assert cloned.lines is not original.lines
    assert cloned.lines[0] is not original.lines[0]
    assert cloned.lines[0].tags is not original.lines[0].tags
    assert cloned.notes is not original.notes
    assert cloned.order_no == "ORD-100-REV"

    cloned.lines[0].boxes = 99
    cloned.lines[0].tags.append("urgent")
    cloned.lines.append(OrderLine(sku="C003", boxes=2))
    cloned.notes["warehouse"] = "WH-WEST"

    assert original.order_no == "ORD-100"
    assert len(original.lines) == 2
    assert original.lines[0].boxes == 3
    assert original.lines[0].tags == ["standard"]
    assert original.lines[1].boxes == 5
    assert original.notes == {"warehouse": "WH-EAST"}


def test_compliant_isolated_clone_handles_empty_draft() -> None:
    """Cloning an empty draft produces independent empty containers."""
    original = OrderDraft(order_no="ORD-EMPTY")
    cloned = clone_order_draft_isolated(original, new_order_no="ORD-EMPTY-COPY")

    cloned.lines.append(OrderLine(sku="X001", boxes=1))
    cloned.notes["origin"] = "copy"

    assert original.lines == []
    assert original.notes == {}


def test_intentional_shared_readonly_reference_table_and_frozen_snapshot() -> None:
    """Read-only reference tables may be shared; truly immutable snapshots are hashable."""
    shared_catalog: MappingProxyType[str, int] = MappingProxyType(
        {"A001": 2, "B002": 6}
    )

    # Intentional sharing of read-only reference catalog: multiple drafts read the same
    # proxy safely (MappingProxyType exposes no mutation interface) while keeping draft
    # state isolated.
    draft_a = OrderDraft(
        order_no="ORD-A",
        lines=[OrderLine(sku="A001", boxes=shared_catalog["A001"])],
    )
    draft_b = clone_order_draft_isolated(draft_a, new_order_no="ORD-B")
    draft_b.lines[0].boxes = 10

    assert shared_catalog["A001"] == 2
    assert not hasattr(shared_catalog, "__setitem__")
    assert draft_a.lines[0].boxes == 2
    assert draft_b.lines[0].boxes == 10

    # B2: Truly immutable snapshot has immutable tuple of immutable FrozenOrderLine items
    snap = FrozenOrderSnapshot(
        order_no="ORD-SNAP-1",
        lines=(
            FrozenOrderLine(sku="A001", boxes=2, tags=("standard",)),
            FrozenOrderLine(sku="B002", boxes=6, tags=("cold-chain",)),
        ),
    )
    assert hash(snap) == hash(
        FrozenOrderSnapshot(
            order_no="ORD-SNAP-1",
            lines=(
                FrozenOrderLine(sku="A001", boxes=2, tags=("standard",)),
                FrozenOrderLine(sku="B002", boxes=6, tags=("cold-chain",)),
            ),
        )
    )
    with pytest.raises(AttributeError):
        setattr(snap.lines[0], "boxes", 99)
