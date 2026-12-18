"""Counterexamples illustrating boundaries beyond static lint and type checking."""

from __future__ import annotations

import json

from examples.replenishment.importer import calculate_units


def parse_boxes_relying_on_annotation_only(raw_json: str) -> int:
    """Counterexample 1 for PY-VAL-001: trusts json.loads output without validation.

    ``json.loads`` returns ``Any`` in typeshed, so mypy cannot reject external payloads
    such as ``{"boxes": "3"}`` or ``{"boxes": true}`` unless validated at runtime.
    """
    payload = json.loads(raw_json)
    boxes: int = payload["boxes"]
    return calculate_units(boxes)


def parse_boxes_isinstance_int_only(value: object) -> int:
    """Counterexample 2 for PY-VAL-001: isinstance(True, int) evaluates to True.

    In Python ``bool`` is a subclass of ``int``, so ``isinstance(True, int)`` and
    ``True > 0`` both hold and silently accept booleans as positive box counts.
    """
    if not isinstance(value, int) or value <= 0:
        raise ValueError("boxes must be a positive integer")
    return calculate_units(value)


def collect_boxes_truthy_fallback(
    quantity: int,
    items: list[int] | None = None,
) -> list[int]:
    """Counterexample for PY-FUN-001: ``items or []`` drops caller's empty list.

    An explicit empty list ``[]`` is falsy, so ``items or []`` allocates a brand-new
    list instead of mutating the caller-provided list in place.
    """
    target = items or []
    target.append(quantity)
    return target
