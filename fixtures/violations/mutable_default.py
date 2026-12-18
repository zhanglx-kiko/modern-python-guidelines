"""Intentional PY-FUN-001 violation fixture for Ruff B006 verification."""

from __future__ import annotations


def collect_boxes_violation(quantity: int, items: list[int] = []) -> list[int]:
    """Append to a mutable default list shared across omitted-argument calls."""
    items.append(quantity)
    return items
