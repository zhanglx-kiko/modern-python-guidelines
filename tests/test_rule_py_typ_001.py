"""Behavioral tests for PY-TYP-001 (static typing vs CPython runtime boundary)."""

from __future__ import annotations

import json
import sys

from examples.replenishment.importer import calculate_units
from fixtures.counterexamples.runtime_validation_gaps import (
    parse_boxes_relying_on_annotation_only,
)
from tools._common import REPO_ROOT, run_utf8_subprocess


def test_compliant_calculate_units_accepts_int() -> None:
    """Compliant statically typed calls compute exact units."""
    assert calculate_units(1) == 2
    assert calculate_units(3) == 6
    assert calculate_units(10) == 20


def test_violation_runtime_repeats_string_without_type_enforcement() -> None:
    """Plain CPython executes `"3" * 2 == "33"` without enforcing `boxes: int`."""
    script = (
        "import json; "
        "from fixtures.violations.wrong_argument import "
        "invoke_calculate_units_with_str; "
        "value = invoke_calculate_units_with_str(); "
        "print(json.dumps({'type': type(value).__name__, 'value': value}))"
    )
    res = run_utf8_subprocess([sys.executable, "-c", script], REPO_ROOT)
    assert res.decode_error is None
    assert res.returncode == 0, res.stderr
    payload: object = json.loads(res.stdout)
    assert payload == {"type": "str", "value": "33"}


def test_annotation_only_counterexample_fails_at_json_any_boundary() -> None:
    """External JSON `Any` payloads bypass mypy and produce wrong runtime values."""
    str_result: object = parse_boxes_relying_on_annotation_only(
        '{"sku":"D004","boxes":"3"}'
    )
    assert str_result == "33"

    bool_result = parse_boxes_relying_on_annotation_only('{"sku":"B002","boxes":true}')
    assert bool_result == 2
