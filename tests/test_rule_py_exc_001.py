"""Behavioral tests for PY-EXC-001 (domain exception translation and chaining)."""

from __future__ import annotations

import json

import pytest

from examples.patterns.core_patterns import (
    ReplenishmentParseError,
    parse_order_payload_strict,
)
from fixtures.counterexamples.stage2_rule_gaps import parse_order_payload_loses_cause


def test_compliant_parse_order_payload_succeeds_for_valid_input() -> None:
    """Valid JSON objects pass validation and return typed SKU and box count."""
    assert parse_order_payload_strict(1, '{"sku":"A001","boxes":4}') == ("A001", 4)


def test_compliant_translation_preserves_explicit_json_and_validation_causes() -> None:
    """Domain exceptions raised via `from exc` preserve exact `__cause__` objects."""
    with pytest.raises(ReplenishmentParseError) as json_exc_info:
        parse_order_payload_strict(2, "{broken json")

    err = json_exc_info.value
    assert err.line_number == 2
    assert err.reason == "invalid JSON payload"
    assert isinstance(err.__cause__, json.JSONDecodeError)
    assert err.__suppress_context__ is True

    with pytest.raises(ReplenishmentParseError) as val_exc_info:
        parse_order_payload_strict(3, '{"sku":"B002","boxes":true}')

    val_err = val_exc_info.value
    assert val_err.line_number == 3
    assert val_err.reason == "invalid replenishment fields"
    assert isinstance(val_err.__cause__, ValueError)
    assert val_err.__suppress_context__ is True

    with pytest.raises(ReplenishmentParseError) as obj_exc_info:
        parse_order_payload_strict(4, "[1, 2, 3]")
    assert obj_exc_info.value.line_number == 4
    assert obj_exc_info.value.__cause__ is None


def test_counterexample_omits_from_clause_and_leaves_cause_none() -> None:
    """Omitting `from exc` leaves `__cause__` as None (only implicit `__context__`)."""
    with pytest.raises(ReplenishmentParseError) as exc_info:
        parse_order_payload_loses_cause(2, "{broken json")

    err = exc_info.value
    assert err.line_number == 2
    assert err.__cause__ is None
    assert isinstance(err.__context__, json.JSONDecodeError)
    assert err.__suppress_context__ is False


def test_compliant_parser_reuses_strict_json_contract_for_duplicate_keys_and_nan() -> (
    None
):
    """B8: `parse_order_payload_strict` rejects duplicate keys and NaN with preserved cause."""
    with pytest.raises(ReplenishmentParseError) as dup_exc_info:
        parse_order_payload_strict(5, '{"sku":"A001","boxes":2,"boxes":4}')
    assert dup_exc_info.value.line_number == 5
    assert dup_exc_info.value.reason == "invalid JSON payload"
    assert isinstance(dup_exc_info.value.__cause__, ValueError)

    with pytest.raises(ReplenishmentParseError) as nan_exc_info:
        parse_order_payload_strict(6, '{"sku":"A001","boxes":2,"note":NaN}')
    assert nan_exc_info.value.line_number == 6
    assert nan_exc_info.value.reason == "invalid JSON payload"
    assert isinstance(nan_exc_info.value.__cause__, ValueError)
