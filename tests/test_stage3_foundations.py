"""Behavioral tests for Stage 3 foundational rules.

Covers PY-NAM-001, PY-MOD-001, PY-MOD-002, PY-OBJ-002, PY-CLS-001, PY-CLS-002, and PY-TYP-002.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import warnings
from pathlib import Path

import pytest

from examples import replenishment as replenishment_pkg
from examples.patterns import api_and_modules
from examples.patterns.api_and_modules import (
    FinalizedOrder,
    MutableOrderDraft,
    build_runtime_settings_lazy,
    extract_positive_box_count,
    fetch_order_legacy,
    fetch_order_payload,
    list_explicit_public_exports,
    resolve_optional_limit,
    resolve_patch_value,
    summarize_order_value,
)
from fixtures.counterexamples.stage3_patterns import (
    SharedTagsBrokenOrder,
    extract_boxes_skipping_bool_check,
    fetch_ambiguous_positional,
    inspect_public_exports_without_all,
    resolve_limit_truthy_bug,
    simulate_import_time_side_effect,
    summarize_order_with_untyped_tuples,
)
from fixtures.violations.none_comparison import is_missing_sku_violation


def test_py_nam_001_keyword_only_explicit_units_and_deprecation_shim() -> None:
    """PY-NAM-001: Keyword-only explicit-unit API rejects invalid units and deprecates legacy wrapper."""
    req = fetch_order_payload(
        "https://api.example.invalid/orders",
        timeout_seconds=12.5,
        bypass_cache=True,
        max_retries=2,
    )
    assert req == {
        "url": "https://api.example.invalid/orders",
        "timeout_seconds": 12.5,
        "bypass_cache": True,
        "max_retries": 2,
    }

    with pytest.raises(ValueError):
        fetch_order_payload("https://api.example.invalid/orders", timeout_seconds=0)

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        legacy_req = fetch_order_legacy(
            "https://api.example.invalid/orders", 15, True, 1
        )
    assert len(caught) == 1
    assert issubclass(caught[0].category, DeprecationWarning)
    assert legacy_req["timeout_seconds"] == 15.0

    # Contrast counterexample accepts positional args with opaque semantics
    opaque = fetch_ambiguous_positional(
        "https://api.example.invalid/orders", 5000, True, 0
    )
    assert opaque["t"] == 5000


def test_py_mod_001_lazy_runtime_settings_vs_import_time_side_effect() -> None:
    """PY-MOD-001: Explicit call parses an injected mapping. The fixture simulates eager mutation."""
    region, workers = build_runtime_settings_lazy(
        {"APP_REGION": "cn-west", "APP_MAX_WORKERS": "8"}
    )
    assert region == "cn-west"
    assert workers == 8
    assert build_runtime_settings_lazy({}) == ("cn-east", 4)
    with pytest.raises(ValueError):
        build_runtime_settings_lazy({"APP_MAX_WORKERS": "0"})

    log: list[str] = []
    assert simulate_import_time_side_effect(log) == "mutated_global_state"
    assert log == ["eager_io_on_import"]


def test_py_mod_002_explicit_all_exports_boundary() -> None:
    """PY-MOD-002: Public packages define explicit __all__ so imported helpers do not leak."""
    exports = list_explicit_public_exports(vars(api_and_modules))
    assert "fetch_order_payload" in exports
    assert "warnings" not in exports
    assert "import_replenishment_file" in list_explicit_public_exports(
        vars(replenishment_pkg)
    )
    with pytest.raises(ValueError, match="__all__"):
        list_explicit_public_exports({"public_fn": object()})

    leaked = inspect_public_exports_without_all(
        {"json": object(), "Path": object(), "public_fn": object(), "_helper": object()}
    )
    assert leaked == ["Path", "json", "public_fn"]


def test_py_obj_002_is_none_preserves_zero_and_static_fixture_executes() -> None:
    """PY-OBJ-002: Explicit `is None` preserves valid 0; `limit or default` drops 0."""
    assert resolve_optional_limit(None, default_limit=50) == 50
    assert resolve_optional_limit(0, default_limit=50) == 0
    assert resolve_optional_limit(25, default_limit=50) == 25
    with pytest.raises(ValueError):
        resolve_optional_limit(-1)

    # Counterexample replaces explicit 0 with default_limit!
    assert resolve_limit_truthy_bug(0, default_limit=50) == 50

    # PATCH: omitted keeps the current value, explicit null clears it,
    # and an explicit 0 is a real value, not "missing".
    assert resolve_patch_value({}, "note", "old") == "old"
    assert resolve_patch_value({"note": None}, "note", "old") is None
    assert resolve_patch_value({"note": 0}, "note", "old") == 0

    # Static Ruff E711 violation fixture still runs at runtime, demonstrating why linter matters
    assert is_missing_sku_violation(None) is True
    assert is_missing_sku_violation("A001") is False


def test_py_cls_001_isolated_default_factory_and_frozen_tuple_vs_shared_class_attr() -> (
    None
):
    """PY-CLS-001: Mutable class attributes pollute siblings; default_factory & frozen tuple isolate."""
    broken_a = SharedTagsBrokenOrder("ORD-1")
    broken_b = SharedTagsBrokenOrder("ORD-2")
    broken_a.tags.clear()
    broken_a.tags.append("urgent")
    try:
        assert broken_b.tags == ["urgent"]
        assert broken_a.tags is broken_b.tags
    finally:
        broken_a.tags.clear()

    draft_a = MutableOrderDraft("ORD-1")
    draft_b = MutableOrderDraft("ORD-2")
    draft_a.tags.append("urgent")
    assert draft_b.tags == []
    assert draft_a.tags is not draft_b.tags

    finalized = FinalizedOrder("ORD-1", tags=("standard",))
    assert hash(finalized) == hash(FinalizedOrder("ORD-1", tags=("standard",)))
    with pytest.raises(AttributeError):
        setattr(finalized, "order_id", "ORD-999")


def test_py_cls_002_protocol_typeddict_namedtuple_role_selection() -> None:
    """PY-CLS-002 (Reference): Structural Protocol + TypedDict + NamedTuple decouple without ABC boilerplate."""

    class _InMemoryPrices:
        def __init__(self, table: dict[str, int]) -> None:
            self._table = table

        def get_unit_price_cents(self, sku: str) -> int:
            return self._table[sku]

    summary = summarize_order_value(
        "ORD-500",
        {"A001": 3, "B002": 2},
        _InMemoryPrices({"A001": 150, "B002": 400}),
    )
    assert summary == {"order_id": "ORD-500", "total_cents": 1250}

    with pytest.raises(ValueError):
        summarize_order_value(
            "ORD-500",
            {"A001": -1},
            _InMemoryPrices({"A001": 150}),
        )

    raw_tuple_result = summarize_order_with_untyped_tuples(
        [("A001", 3, 150), ("B002", 2, 400)]
    )
    assert raw_tuple_result == {"total": 1250}


def test_py_typ_002_object_narrowing_rejects_bool_and_non_mappings() -> None:
    """PY-TYP-002: Accepting `object` enforces explicit narrowing and rejects bool/str/list."""
    assert extract_positive_box_count({"boxes": 4}) == 4
    for bad in ({"boxes": True}, {"boxes": "4"}, {"boxes": 0}, [1, 2], "raw"):
        with pytest.raises(ValueError):
            extract_positive_box_count(bad)

    # Counterexample fails to exclude bool because isinstance(True, int) is True
    assert extract_boxes_skipping_bool_check({"boxes": True}) is True


def test_py_mod_001_first_import_writes_no_files(tmp_path: Path) -> None:
    """Observe file creation in a fresh cwd and write-mode open events during import."""
    root = Path(__file__).resolve().parents[1]
    shutil.copytree(
        root / "examples",
        tmp_path / "examples",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    probe = """
import os, sys
sys.path.insert(0, os.getcwd())
assert "examples.patterns.api_and_modules" not in sys.modules
writes = []
def observe(event, args):
    if event == "open" and args[2] & (os.O_CREAT | os.O_TRUNC | os.O_WRONLY | os.O_RDWR):
        writes.append(event)
sys.addaudithook(observe)
import examples.patterns.api_and_modules
if writes:
    sys.exit(42)
"""

    def run() -> int:
        return subprocess.run(
            [sys.executable, "-I", "-B", "-c", probe],
            cwd=tmp_path,
            timeout=10,
            capture_output=True,
        ).returncode

    marker = tmp_path / "probe.txt"
    assert run() == 0 and not marker.exists()
    with (tmp_path / "examples/patterns/api_and_modules.py").open(
        "a", encoding="utf-8", newline="\n"
    ) as handle:
        handle.write(
            '\nfrom pathlib import Path\nPath("probe.txt").write_bytes(b"observed")\n'
        )
    assert run() == 42
    assert marker.read_bytes() == b"observed"


def test_py_obj_002_overloaded_equality_does_not_mean_absence() -> None:
    class Sku(str):
        def __eq__(self, other: object) -> bool:
            return other is None or super().__eq__(other)

    sku = Sku("A001")
    assert is_missing_sku_violation(sku)
    assert sku is not None
