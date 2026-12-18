"""Behavioral tests for PY-VAL-001 (external input contract validation)."""

from __future__ import annotations

import pytest

from examples.replenishment.importer import (
    MAX_BOXES_PER_RECORD,
    ImportErrorCode,
    ImportErrorRecord,
    ReplenishmentRecord,
    parse_replenishment_line,
    validate_boxes,
    validate_sku,
)
from fixtures.counterexamples.runtime_validation_gaps import (
    parse_boxes_isinstance_int_only,
    parse_boxes_relying_on_annotation_only,
)


@pytest.mark.parametrize("boxes", [1, 2, 3, 50, 10_000, 999_999, 1_000_000])
def test_validate_boxes_accepts_positive_integers_including_boundary_one(
    boxes: int,
) -> None:
    """Contract boundaries 1, 999_999, and 1_000_000 plus ordinary positive ints pass."""
    validated = validate_boxes(boxes)
    assert validated == boxes
    assert type(validated) is int


@pytest.mark.parametrize(
    "bad_value",
    [
        True,
        False,
        0,
        -1,
        -99,
        1_000_001,
        10**20,
        "3",
        "1",
        "1000000",
        3.0,
        1.5,
        1_000_000.0,
        None,
        [],
        {"boxes": 1},
    ],
)
def test_validate_boxes_rejects_booleans_zero_negatives_strings_floats_and_none(
    bad_value: object,
) -> None:
    """Booleans, zero, negatives, >1_000_000 ints, strings, floats, None fail."""
    with pytest.raises(ValueError, match="strict built-in int"):
        validate_boxes(bad_value)


def test_p2_01_boxes_contract_upper_bound_independent_of_implementation_constant() -> (
    None
):
    """P2-01: Assert the 1_000_000 box contract independently of MAX_BOXES_PER_RECORD."""
    assert MAX_BOXES_PER_RECORD == 1_000_000
    assert validate_boxes(999_999) == 999_999
    assert validate_boxes(1_000_000) == 1_000_000
    for forbidden in (1_000_001, True, False, 0, "1000000", 1_000_000.0):
        with pytest.raises(ValueError, match="strict built-in int"):
            validate_boxes(forbidden)


def test_validate_sku_accepts_non_empty_and_rejects_invalid_values() -> None:
    """Valid ASCII, Chinese, and astral Unicode SKUs pass; surrogates/blanks fail."""
    assert validate_sku("A001") == "A001"
    assert validate_sku("SKU-2026-01") == "SKU-2026-01"
    assert validate_sku("补货-甲01") == "补货-甲01"
    assert validate_sku("SKU-📦-𠀀") == "SKU-📦-𠀀"

    for bad_sku in (
        "",
        "   ",
        "\t\n",
        "BAD-\ud800",
        "BAD-\udfff",
        None,
        123,
        True,
        ["A001"],
    ):
        with pytest.raises(ValueError, match="non-empty valid Unicode string"):
            validate_sku(bad_sku)


def test_parse_replenishment_line_handles_missing_and_invalid_fields() -> None:
    """Missing sku, invalid sku, missing boxes, and invalid boxes yield exact codes."""
    ok = parse_replenishment_line(1, '{"sku":"A001","boxes":1}')
    assert ok == ReplenishmentRecord(line_number=1, sku="A001", boxes=1, units=2)

    missing_sku = parse_replenishment_line(2, '{"boxes":2}')
    assert isinstance(missing_sku, ImportErrorRecord)
    assert missing_sku.line_number == 2
    assert missing_sku.code is ImportErrorCode.MISSING_SKU

    invalid_sku = parse_replenishment_line(3, '{"sku":"   ","boxes":2}')
    assert isinstance(invalid_sku, ImportErrorRecord)
    assert invalid_sku.line_number == 3
    assert invalid_sku.code is ImportErrorCode.INVALID_SKU

    missing_boxes = parse_replenishment_line(4, '{"sku":"A001"}')
    assert isinstance(missing_boxes, ImportErrorRecord)
    assert missing_boxes.line_number == 4
    assert missing_boxes.code is ImportErrorCode.MISSING_BOXES

    null_boxes = parse_replenishment_line(5, '{"sku":"A001","boxes":null}')
    assert isinstance(null_boxes, ImportErrorRecord)
    assert null_boxes.line_number == 5
    assert null_boxes.code is ImportErrorCode.INVALID_BOXES


def test_counterexample_isinstance_int_silently_accepts_true() -> None:
    """Contrast naive isinstance(value, int) against strict contract validation."""
    assert isinstance(True, int) is True
    assert parse_boxes_isinstance_int_only(True) == 2

    with pytest.raises(ValueError):
        validate_boxes(True)


def test_counterexample_annotation_only_silently_accepts_str_and_bool() -> None:
    """Contrast annotation-only JSON parsing against strict contract validation."""
    assert parse_boxes_relying_on_annotation_only('{"sku":"B002","boxes":true}') == 2

    bad_bool_line = parse_replenishment_line(1, '{"sku":"B002","boxes":true}')
    assert isinstance(bad_bool_line, ImportErrorRecord)
    assert bad_bool_line.code is ImportErrorCode.INVALID_BOXES

    bad_str_line = parse_replenishment_line(2, '{"sku":"D004","boxes":"3"}')
    assert isinstance(bad_str_line, ImportErrorRecord)
    assert bad_str_line.code is ImportErrorCode.INVALID_BOXES
