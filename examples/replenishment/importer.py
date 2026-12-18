"""Compliant replenishment importer for PY-FUN-001, PY-TYP-001, and PY-VAL-001."""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Final

UNITS_PER_BOX: Final[int] = 2
# Sample-specific business contract upper bound per single replenishment line.
# Keeps calculated units bounded and safely serializable in JSON without weakening
# CPython's integer-string conversion safeguards; not a general Python rule.
MAX_BOXES_PER_RECORD: Final[int] = 1_000_000


class ImportErrorCode(StrEnum):
    """Stable machine-readable error codes for line-level replenishment validation."""

    INVALID_JSON = "invalid_json"
    INVALID_RECORD = "invalid_record"
    MISSING_SKU = "missing_sku"
    INVALID_SKU = "invalid_sku"
    MISSING_BOXES = "missing_boxes"
    INVALID_BOXES = "invalid_boxes"


@dataclass(frozen=True, slots=True)
class ReplenishmentRecord:
    """Validated replenishment line with computed unit count."""

    line_number: int
    sku: str
    boxes: int
    units: int

    def to_dict(self) -> dict[str, int | str]:
        return {
            "line_number": self.line_number,
            "sku": self.sku,
            "boxes": self.boxes,
            "units": self.units,
        }


@dataclass(frozen=True, slots=True)
class ImportErrorRecord:
    """Line-level failure preserved without aborting subsequent valid lines."""

    line_number: int
    code: ImportErrorCode
    detail: str

    def to_dict(self) -> dict[str, int | str]:
        return {
            "line_number": self.line_number,
            "code": self.code.value,
            "detail": self.detail,
        }


@dataclass(frozen=True, slots=True)
class ImportReport:
    """Isolated result container for a single replenishment import run."""

    source: str
    records: list[ReplenishmentRecord]
    errors: list[ImportErrorRecord]

    @property
    def succeeded_count(self) -> int:
        return len(self.records)

    @property
    def failed_count(self) -> int:
        return len(self.errors)

    def to_dict(self) -> dict[str, object]:
        return {
            "source": self.source,
            "succeeded_count": self.succeeded_count,
            "failed_count": self.failed_count,
            "records": [record.to_dict() for record in self.records],
            "errors": [error.to_dict() for error in self.errors],
        }


def collect_box_quantities(
    quantity: int,
    items: list[int] | None = None,
) -> list[int]:
    """Append a box quantity to a caller-supplied list or a fresh per-call list.

    Ref: PY-FUN-001. Uses an explicit ``is None`` check rather than ``items or []``
    so a caller passing an explicit empty list retains its original list identity.
    """
    if items is None:
        items = []
    items.append(quantity)
    return items


def calculate_units(boxes: int) -> int:
    """Convert a validated box count into individual units (2 units per box).

    Ref: PY-TYP-001. Declares a typed internal contract; external inputs must pass
    runtime contract validation (PY-VAL-001) before reaching this function.
    """
    return boxes * UNITS_PER_BOX


def _contains_unicode_surrogate(text: str) -> bool:
    return any(0xD800 <= ord(ch) <= 0xDFFF for ch in text)


def validate_sku(value: object) -> str:
    """Validate that an external SKU is a non-empty, UTF-8 encodable string.

    Ref: PY-VAL-001. Rejects non-strings, empty or whitespace-only strings, and
    strings containing lone Unicode surrogate code points (U+D800..U+DFFF).
    Valid Unicode characters (including Chinese and astral-plane characters) pass.
    """
    if (
        isinstance(value, str)
        and value.strip() != ""
        and not _contains_unicode_surrogate(value)
    ):
        return value
    raise ValueError("sku must be a non-empty valid Unicode string without surrogates")


def validate_boxes(value: object) -> int:
    """Validate that an external box count is a strict built-in positive integer.

    Ref: PY-VAL-001. Because ``bool`` is a subclass of ``int`` in Python,
    ``isinstance(True, int)`` is ``True``; this contract uses ``type(value) is int``
    specifically for the JSON integer boundary, enforces ``1 <= value <= 1_000_000``,
    and rejects booleans, strings, floats, zero, negatives, and out-of-range values.
    """
    if type(value) is int and 1 <= value <= MAX_BOXES_PER_RECORD:
        return value
    raise ValueError(
        f"boxes must be a strict built-in int between 1 and {MAX_BOXES_PER_RECORD} "
        "(bool is not accepted)"
    )


def _reject_json_constant(token: str) -> object:
    raise ValueError(f"non-standard JSON numeric constant is not allowed: {token}")


def _parse_unique_json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, val in pairs:
        if key in result:
            raise ValueError("duplicate field name in JSON object")
        result[key] = val
    return result


def parse_strict_json_value(raw_json: str) -> object:
    """Decode strict JSON rejecting non-standard constants and duplicate object keys.

    Shared parsing primitive used by both the replenishment importer and exception
    chaining examples so identical business payloads follow one consistent JSON
    contract (rejecting ``NaN``, ``Infinity``, ``-Infinity``, and duplicate keys).
    """
    return json.loads(
        raw_json,
        parse_constant=_reject_json_constant,
        object_pairs_hook=_parse_unique_json_object,
    )


def parse_replenishment_line(
    line_number: int,
    raw_line: str,
) -> ReplenishmentRecord | ImportErrorRecord | None:
    """Parse and validate a single JSON Lines record.

    Contract:
    - Blank or whitespace-only lines return ``None`` while preserving physical line
      numbers for subsequent records.
    - Non-standard JSON constants (``NaN``, ``Infinity``, ``-Infinity``), duplicate
      object keys, and integer-string conversion limit violations are isolated as
      ``invalid_json`` record errors without weakening interpreter safeguards.
    - This sample does not impose a uniform cross-interpreter JSON nesting depth cap:
      when an interpreter's JSON parser rejects deep nesting with ``RecursionError``,
      the line is isolated as ``invalid_json`` while preserving subsequent valid lines;
      when the parser succeeds and required business fields (``sku``, ``boxes``) pass
      validation, unknown extra fields are ignored for additive forward compatibility.
    - ``sku`` is validated before ``boxes``.
    """
    if raw_line.strip() == "":
        return None

    try:
        payload: object = parse_strict_json_value(raw_line)
    except json.JSONDecodeError:
        return ImportErrorRecord(
            line_number=line_number,
            code=ImportErrorCode.INVALID_JSON,
            detail="malformed JSON syntax",
        )
    except ValueError:
        return ImportErrorRecord(
            line_number=line_number,
            code=ImportErrorCode.INVALID_JSON,
            detail=(
                "JSON value rejected (non-standard constant, duplicate key, or "
                "integer conversion digit limit exceeded)"
            ),
        )
    except RecursionError:
        return ImportErrorRecord(
            line_number=line_number,
            code=ImportErrorCode.INVALID_JSON,
            detail="JSON nesting depth exceeds parser recursion limit",
        )

    if not isinstance(payload, dict):
        return ImportErrorRecord(
            line_number=line_number,
            code=ImportErrorCode.INVALID_RECORD,
            detail="JSON line must decode to an object",
        )

    if "sku" not in payload:
        return ImportErrorRecord(
            line_number=line_number,
            code=ImportErrorCode.MISSING_SKU,
            detail="missing required field: sku",
        )

    raw_sku: object = payload["sku"]
    try:
        sku = validate_sku(raw_sku)
    except ValueError as exc:
        return ImportErrorRecord(
            line_number=line_number,
            code=ImportErrorCode.INVALID_SKU,
            detail=str(exc),
        )

    if "boxes" not in payload:
        return ImportErrorRecord(
            line_number=line_number,
            code=ImportErrorCode.MISSING_BOXES,
            detail="missing required field: boxes",
        )

    raw_boxes: object = payload["boxes"]
    try:
        boxes = validate_boxes(raw_boxes)
    except ValueError as exc:
        return ImportErrorRecord(
            line_number=line_number,
            code=ImportErrorCode.INVALID_BOXES,
            detail=str(exc),
        )

    return ReplenishmentRecord(
        line_number=line_number,
        sku=sku,
        boxes=boxes,
        units=calculate_units(boxes),
    )


def import_replenishment_lines(
    lines: Iterable[str],
    source: str = "<memory>",
) -> ImportReport:
    """Import replenishment records line by line into an aggregated ``ImportReport``.

    Reads input lazily one line at a time, while accumulating all accepted
    ``records`` and rejected ``errors`` in memory (O(N) report size) to satisfy
    the CLI full-summary JSON output contract. For unbounded datasets requiring
    bounded memory, stream and emit records/errors incrementally per batch.
    """
    records: list[ReplenishmentRecord] = []
    errors: list[ImportErrorRecord] = []

    for line_number, raw_line in enumerate(lines, start=1):
        outcome = parse_replenishment_line(line_number, raw_line)
        if outcome is None:
            continue
        if isinstance(outcome, ReplenishmentRecord):
            records.append(outcome)
        else:
            errors.append(outcome)

    return ImportReport(source=source, records=records, errors=errors)


def import_replenishment_file(path: Path | str) -> ImportReport:
    """Read a UTF-8 JSON Lines file and import each replenishment record."""
    file_path = Path(path)
    with file_path.open("r", encoding="utf-8") as handle:
        return import_replenishment_lines(handle, source=file_path.as_posix())
