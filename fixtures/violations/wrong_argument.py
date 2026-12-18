"""Intentional PY-TYP-001 violation fixture for mypy arg-type verification."""

from __future__ import annotations

from examples.replenishment.importer import calculate_units


def invoke_calculate_units_with_str() -> int:
    """Pass a known str into calculate_units(boxes: int) to trigger mypy arg-type."""
    raw_boxes: str = "3"
    return calculate_units(raw_boxes)
