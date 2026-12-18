"""Behavioral tests for PY-FUN-001 (mutable default parameter state sharing)."""

from __future__ import annotations

import importlib.util
from collections.abc import Callable
from pathlib import Path

from examples.replenishment.importer import collect_box_quantities
from fixtures.counterexamples.runtime_validation_gaps import (
    collect_boxes_truthy_fallback,
)
from tools._common import REPO_ROOT


def _load_fresh_violation_fn() -> Callable[[int], object]:
    """Load an isolated instance of mutable_default.py so tests never share globals."""
    module_path = REPO_ROOT / "fixtures" / "violations" / "mutable_default.py"
    spec = importlib.util.spec_from_file_location(
        "isolated_mutable_default_fixture",
        module_path,
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    fn: object = getattr(module, "collect_boxes_violation")
    assert callable(fn)
    return fn


def test_violation_shares_default_list_identity_and_mutates_previous_result() -> None:
    """Two omitted calls to the violation share object identity and mutate state."""
    collect_violation = _load_fresh_violation_fn()

    first = collect_violation(3)
    assert first == [3]

    second = collect_violation(5)

    assert first is second
    assert second == [3, 5]
    assert first == [3, 5]


def test_violation_loads_cleanly_without_order_dependence() -> None:
    """A fresh load starts cleanly, proving tests do not rely on polluted defaults."""
    collect_violation = _load_fresh_violation_fn()
    result = collect_violation(7)
    assert result == [7]


def test_compliant_omitted_calls_return_independent_lists() -> None:
    """Omitted calls to the compliant function return distinct lists and contents."""
    first = collect_box_quantities(3)
    second = collect_box_quantities(5)

    assert first is not second
    assert first == [3]
    assert second == [5]


def test_compliant_explicit_empty_list_preserves_identity() -> None:
    """Passing an explicit empty list preserves the caller's list object identity."""
    caller_list: list[int] = []
    returned = collect_box_quantities(4, caller_list)

    assert returned is caller_list
    assert caller_list == [4]


def test_compliant_explicit_non_empty_list_mutates_in_place() -> None:
    """Passing an explicit non-empty list appends in place and preserves identity."""
    caller_list = [1, 2]
    returned = collect_box_quantities(3, caller_list)

    assert returned is caller_list
    assert caller_list == [1, 2, 3]


def test_truthy_fallback_counterexample_breaks_empty_list_identity() -> None:
    """Demonstrate why `items or []` must not replace an explicit `is None` check."""
    caller_list: list[int] = []
    returned = collect_boxes_truthy_fallback(4, caller_list)

    assert returned == [4]
    assert returned is not caller_list
    assert caller_list == []


def test_fixture_file_path_exists() -> None:
    fixture = Path(REPO_ROOT / "fixtures" / "violations" / "mutable_default.py")
    assert fixture.is_file()
