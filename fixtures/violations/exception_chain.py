import json

from examples.patterns.core_patterns import ReplenishmentParseError
from examples.replenishment.importer import (
    parse_strict_json_value,
    validate_boxes,
    validate_sku,
)


def parse_order_payload_loses_cause(line_number: int, raw_json: str) -> tuple[str, int]:
    """Counterexample for PY-EXC-001: omits ``from exc`` when raising domain error.

    Reuses ``parse_strict_json_value`` so the JSON parsing contract matches the
    compliant parser, while omitting an explicit ``from`` clause leaves
    ``__cause__`` as ``None``.
    """
    try:
        payload: object = parse_strict_json_value(raw_json)
    except (json.JSONDecodeError, ValueError):
        raise ReplenishmentParseError(line_number, "invalid JSON payload")

    if not isinstance(payload, dict):
        raise ReplenishmentParseError(line_number, "payload must be a JSON object")

    try:
        sku = validate_sku(payload.get("sku"))
        boxes = validate_boxes(payload.get("boxes"))
    except ValueError:
        raise ReplenishmentParseError(line_number, "invalid replenishment fields")

    return sku, boxes
