"""Compliant examples for PY-OBJ-001, PY-ITR-001, PY-FUN-002, and PY-EXC-001."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from functools import partial

from examples.replenishment.importer import (
    parse_strict_json_value,
    validate_boxes,
    validate_sku,
)


@dataclass(frozen=True, slots=True)
class FrozenOrderLine:
    """Truly immutable value-object line item (hashable and safe in immutable snapshots)."""

    sku: str
    boxes: int
    tags: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class FrozenOrderSnapshot:
    """Truly immutable order snapshot whose nested line elements are also immutable."""

    order_no: str
    lines: tuple[FrozenOrderLine, ...] = ()


@dataclass(slots=True)
class OrderLine:
    """Mutable replenishment order line item with per-line tag metadata."""

    sku: str
    boxes: int
    tags: list[str] = field(default_factory=list)


@dataclass(slots=True)
class OrderDraft:
    """Mutable replenishment order draft containing nested mutable collections."""

    order_no: str
    lines: list[OrderLine] = field(default_factory=list)
    notes: dict[str, str] = field(default_factory=dict)


def clone_order_draft_isolated(
    draft: OrderDraft,
    *,
    new_order_no: str,
) -> OrderDraft:
    """Create an isolated draft copy without sharing nested mutable lines or notes.

    Ref: PY-OBJ-001. Explicitly clones nested mutable containers and line objects
    so subsequent edits to the revised draft never mutate the original snapshot.
    """
    return OrderDraft(
        order_no=new_order_no,
        lines=[
            OrderLine(sku=line.sku, boxes=line.boxes, tags=list(line.tags))
            for line in draft.lines
        ],
        notes=dict(draft.notes),
    )


def count_and_collect_valid_skus(
    raw_skus: Iterable[str],
) -> tuple[int, list[str]]:
    """Count total entries and collect non-empty trimmed SKUs in a single pass.

    Ref: PY-ITR-001. Consumes ``raw_skus`` exactly once so single-pass iterators
    and generators yield the same result as reusable sequences without forcing
    full input buffering upfront.
    """
    total_seen = 0
    valid_skus: list[str] = []
    for raw in raw_skus:
        total_seen += 1
        cleaned = raw.strip()
        if cleaned:
            valid_skus.append(cleaned)
    return total_seen, valid_skus


def make_sku_dispatcher(sku: str) -> Callable[[int], str]:
    """Create a deferred dispatch callback bound to a single SKU value.

    Ref: PY-FUN-002. Capturing ``sku`` in an explicit factory call creates a
    dedicated scope per iteration while keeping the returned callback signature clean.
    """

    def dispatch(boxes: int) -> str:
        return f"{sku}:{boxes}"

    return dispatch


def build_sku_dispatchers(skus: Iterable[str]) -> list[Callable[[int], str]]:
    """Build per-SKU deferred dispatch callbacks with explicit value capture.

    Ref: PY-FUN-002. Delegates each iteration to ``make_sku_dispatcher`` so every
    callback retains its own SKU even when invoked after the loop finishes.
    """
    return [make_sku_dispatcher(sku) for sku in skus]


def format_sku_dispatch(sku: str, boxes: int) -> str:
    """Format a SKU and box quantity dispatch payload."""
    return f"{sku}:{boxes}"


def build_sku_dispatchers_with_partial(
    skus: Iterable[str],
) -> list[Callable[[int], str]]:
    """Alternative PY-FUN-002 binding pattern using ``functools.partial``."""
    return [partial(format_sku_dispatch, sku) for sku in skus]


class ReplenishmentParseError(Exception):
    """Domain error raised when a replenishment JSON payload violates its contract."""

    def __init__(self, line_number: int, reason: str) -> None:
        super().__init__(f"line {line_number}: {reason}")
        self.line_number = line_number
        self.reason = reason


def parse_order_payload_strict(line_number: int, raw_json: str) -> tuple[str, int]:
    """Parse a strict JSON payload and raise a domain error preserving the original cause.

    Ref: PY-EXC-001. Reuses ``parse_strict_json_value`` (rejecting duplicate keys
    and non-standard constants such as ``NaN``/``Infinity``) and uses
    ``raise ... from exc`` whenever translating parsing or field validation
    failures into ``ReplenishmentParseError``.
    """
    try:
        payload: object = parse_strict_json_value(raw_json)
    except (json.JSONDecodeError, ValueError) as exc:
        raise ReplenishmentParseError(line_number, "invalid JSON payload") from exc

    if not isinstance(payload, dict):
        raise ReplenishmentParseError(line_number, "payload must be a JSON object")

    try:
        sku = validate_sku(payload.get("sku"))
        boxes = validate_boxes(payload.get("boxes"))
    except ValueError as exc:
        raise ReplenishmentParseError(
            line_number,
            "invalid replenishment fields",
        ) from exc

    return sku, boxes
