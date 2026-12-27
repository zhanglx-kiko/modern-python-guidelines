"""Tests for the replenishment JSON Lines importer, boundaries, and CLI."""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from examples.replenishment.importer import (
    ImportErrorCode,
    ImportErrorRecord,
    ReplenishmentRecord,
    import_replenishment_file,
    import_replenishment_lines,
)
from tools._common import REPO_ROOT, run_utf8_subprocess


def test_import_all_valid_lines() -> None:
    lines = [
        '{"sku":"A001","boxes":1}\n',
        '{"sku":"B002","boxes":4}\n',
    ]
    report = import_replenishment_lines(lines, source="valid.jsonl")

    assert report.succeeded_count == 2
    assert report.failed_count == 0
    assert report.records == [
        ReplenishmentRecord(line_number=1, sku="A001", boxes=1, units=2),
        ReplenishmentRecord(line_number=2, sku="B002", boxes=4, units=8),
    ]
    assert report.errors == []


def test_import_all_invalid_lines() -> None:
    lines = [
        '{"sku":"A001","boxes":true}\n',
        '{"sku":"","boxes":2}\n',
        '{"sku":"C003","boxes":-5}\n',
    ]
    report = import_replenishment_lines(lines, source="invalid.jsonl")

    assert report.succeeded_count == 0
    assert report.failed_count == 3
    assert [(e.line_number, e.code) for e in report.errors] == [
        (1, ImportErrorCode.INVALID_BOXES),
        (2, ImportErrorCode.INVALID_SKU),
        (3, ImportErrorCode.INVALID_BOXES),
    ]


def test_import_mixed_jsonl_matches_expected_records_and_errors() -> None:
    mixed_path = REPO_ROOT / "examples" / "data" / "mixed.jsonl"
    report = import_replenishment_file(mixed_path)

    assert report.succeeded_count == 2
    assert report.failed_count == 3
    assert report.records == [
        ReplenishmentRecord(line_number=1, sku="A001", boxes=3, units=6),
        ReplenishmentRecord(line_number=3, sku="C003", boxes=2, units=4),
    ]
    assert [(e.line_number, e.code) for e in report.errors] == [
        (2, ImportErrorCode.INVALID_BOXES),
        (4, ImportErrorCode.INVALID_BOXES),
        (5, ImportErrorCode.INVALID_BOXES),
    ]


def test_malformed_json_non_object_missing_fields_and_blank_lines() -> None:
    lines = [
        "\n",
        '{"sku":"A001","boxes":2}\n',
        "   \t  \n",
        "{not valid json\n",
        "[1, 2, 3]\n",
        "123\n",
        '{"sku":"B002"}\n',
        '{"boxes":3}\n',
        '{"sku":"C003","boxes":5}\n',
    ]
    report = import_replenishment_lines(lines, source="edge.jsonl")

    assert report.succeeded_count == 2
    assert report.failed_count == 5
    assert report.records == [
        ReplenishmentRecord(line_number=2, sku="A001", boxes=2, units=4),
        ReplenishmentRecord(line_number=9, sku="C003", boxes=5, units=10),
    ]
    assert [(e.line_number, e.code) for e in report.errors] == [
        (4, ImportErrorCode.INVALID_JSON),
        (5, ImportErrorCode.INVALID_RECORD),
        (6, ImportErrorCode.INVALID_RECORD),
        (7, ImportErrorCode.MISSING_BOXES),
        (8, ImportErrorCode.MISSING_SKU),
    ]


def test_special_json_boundaries_isolated_without_blocking_valid_lines() -> None:
    """Oversized ints, near-limit ints, surrogates, NaN, dup keys, deep nesting."""
    limit = sys.get_int_max_str_digits()
    exceeds_parse_limit = "9" * (limit + 50)
    near_serialize_limit = "5" + ("0" * (limit - 1))
    deeply_nested = ("[" * 2500) + ("]" * 2500)

    lines = [
        f'{{"sku":"OVER1","boxes":{exceeds_parse_limit}}}\n',
        '{"sku":"OK1","boxes":1}\n',
        f'{{"sku":"OVER2","boxes":{near_serialize_limit}}}\n',
        '{"sku":"BAD-\\ud800","boxes":1}\n',
        f"{deeply_nested}\n",
        '{"sku":"NAN1","boxes":NaN}\n',
        '{"sku":"INF1","boxes":Infinity}\n',
        '{"sku":"NINF1","boxes":-Infinity}\n',
        '{"sku":"DUP1","boxes":1,"boxes":2}\n',
        '{"sku":"补货-📦-𠀀","boxes":3,"extra_note":"ignored"}\n',
    ]
    report = import_replenishment_lines(lines, source="adversarial.jsonl")

    assert report.succeeded_count == 2
    assert report.failed_count == 8
    assert report.records == [
        ReplenishmentRecord(line_number=2, sku="OK1", boxes=1, units=2),
        ReplenishmentRecord(line_number=10, sku="补货-📦-𠀀", boxes=3, units=6),
    ]
    error_by_line = {err.line_number: err.code for err in report.errors}
    assert error_by_line[1] is ImportErrorCode.INVALID_JSON
    assert error_by_line[3] is ImportErrorCode.INVALID_BOXES
    assert error_by_line[4] is ImportErrorCode.INVALID_SKU
    # Top-level deep array fails either with RecursionError (INVALID_JSON) or non-object (INVALID_RECORD)
    assert error_by_line[5] in {
        ImportErrorCode.INVALID_JSON,
        ImportErrorCode.INVALID_RECORD,
    }
    assert error_by_line[6] is ImportErrorCode.INVALID_JSON
    assert error_by_line[7] is ImportErrorCode.INVALID_JSON
    assert error_by_line[8] is ImportErrorCode.INVALID_JSON
    assert error_by_line[9] is ImportErrorCode.INVALID_JSON

    # Output must serialize cleanly without ValueError or UnicodeEncodeError
    serialized = json.dumps(report.to_dict(), ensure_ascii=True, allow_nan=False)
    decoded: object = json.loads(serialized)
    assert isinstance(decoded, dict)
    assert decoded["succeeded_count"] == 2
    assert decoded["failed_count"] == 8


def test_p2_02_deeply_nested_unknown_field_contract_and_recursion_error_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """P2-02: Verify exact parser-success vs RecursionError contract on unknown fields.

    Contract:
    - No uniform cross-interpreter JSON depth limit is imposed by this sample.
    - If the interpreter's JSON parser rejects deep nesting with RecursionError
      (observed on CPython 3.11 for 2500-level nesting), line 1 is isolated as
      ``invalid_json`` and line 2 succeeds (CLI exit 3).
    - If the interpreter's JSON parser succeeds (observed on CPython 3.14 / 3.15),
      unknown extra fields are ignored and both lines succeed (CLI exit 0).
    """
    deep_nested_value = ("[" * 2500) + ("]" * 2500)
    line1 = f'{{"sku":"DEEP01","boxes":3,"extra_nested":{deep_nested_value}}}'
    line2 = '{"sku":"NEXT01","boxes":2}'

    sample_file = tmp_path / "deep_unknown_field.jsonl"
    sample_file.write_text(f"{line1}\n{line2}\n", encoding="utf-8", newline="\n")

    # Probe exact interpreter parser capability without mutating sys.setrecursionlimit
    parser_hit_recursion_error = False
    try:
        json.loads(line1)
    except RecursionError:
        parser_hit_recursion_error = True

    report = import_replenishment_file(sample_file)
    cli_res = run_utf8_subprocess(
        [sys.executable, "-m", "examples.replenishment", str(sample_file)],
        REPO_ROOT,
    )
    assert cli_res.decode_error is None
    cli_payload: object = json.loads(cli_res.stdout)
    assert isinstance(cli_payload, dict)

    if parser_hit_recursion_error:
        assert report.succeeded_count == 1
        assert report.failed_count == 1
        assert report.records == [
            ReplenishmentRecord(line_number=2, sku="NEXT01", boxes=2, units=4)
        ]
        assert [(e.line_number, e.code) for e in report.errors] == [
            (1, ImportErrorCode.INVALID_JSON)
        ]
        assert cli_res.returncode == 3
        assert cli_payload["succeeded_count"] == 1
        assert cli_payload["failed_count"] == 1
    else:
        assert report.succeeded_count == 2
        assert report.failed_count == 0
        assert report.records == [
            ReplenishmentRecord(line_number=1, sku="DEEP01", boxes=3, units=6),
            ReplenishmentRecord(line_number=2, sku="NEXT01", boxes=2, units=4),
        ]
        assert report.errors == []
        assert cli_res.returncode == 0
        assert cli_payload["succeeded_count"] == 2
        assert cli_payload["failed_count"] == 0

    # Also deterministically verify the RecursionError isolation branch on every Python version
    real_loads = json.loads
    calls = 0

    def _loads_raising_recursion_once(
        raw: str,
        *,
        parse_constant: Callable[[str], object] | None = None,
        object_pairs_hook: Callable[[list[tuple[str, object]]], object] | None = None,
    ) -> object:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RecursionError("simulated parser recursion depth exceeded")
        return real_loads(
            raw,
            parse_constant=parse_constant,
            object_pairs_hook=object_pairs_hook,
        )

    monkeypatch.setattr(json, "loads", _loads_raising_recursion_once)
    isolated = import_replenishment_lines(
        ['{"sku":"DEEP01","boxes":3}\n', f"{line2}\n"],
        source="simulated_recursion.jsonl",
    )
    assert isolated.succeeded_count == 1
    assert isolated.failed_count == 1
    assert isolated.records == [
        ReplenishmentRecord(line_number=2, sku="NEXT01", boxes=2, units=4)
    ]
    assert [(e.line_number, e.code) for e in isolated.errors] == [
        (1, ImportErrorCode.INVALID_JSON)
    ]


def test_empty_file_and_blank_only_file(tmp_path: Path) -> None:
    empty_file = tmp_path / "empty.jsonl"
    empty_file.write_text("", encoding="utf-8")
    empty_report = import_replenishment_file(empty_file)
    assert empty_report.succeeded_count == 0
    assert empty_report.failed_count == 0
    assert empty_report.records == []
    assert empty_report.errors == []

    blank_file = tmp_path / "blank.jsonl"
    blank_file.write_text("\n   \n\t\n", encoding="utf-8")
    blank_report = import_replenishment_file(blank_file)
    assert blank_report.succeeded_count == 0
    assert blank_report.failed_count == 0


def test_missing_file_raises_file_not_found(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist.jsonl"
    with pytest.raises(FileNotFoundError):
        import_replenishment_file(missing)


def test_consecutive_imports_do_not_share_state(tmp_path: Path) -> None:
    file_a = tmp_path / "batch_a.jsonl"
    file_b = tmp_path / "batch_b.jsonl"
    file_a.write_text(
        '{"sku":"A001","boxes":1}\n{"sku":"A002","boxes":0}\n', encoding="utf-8"
    )
    file_b.write_text('{"sku":"B001","boxes":3}\n', encoding="utf-8")

    report_a = import_replenishment_file(file_a)
    report_b = import_replenishment_file(file_b)

    assert report_a.records is not report_b.records
    assert report_a.errors is not report_b.errors
    assert report_a.records == [
        ReplenishmentRecord(line_number=1, sku="A001", boxes=1, units=2)
    ]
    assert report_a.errors == [
        ImportErrorRecord(
            line_number=2,
            code=ImportErrorCode.INVALID_BOXES,
            detail=(
                "boxes must be a strict built-in int between 1 and 1000000 "
                "(bool is not accepted)"
            ),
        )
    ]
    assert report_b.records == [
        ReplenishmentRecord(line_number=1, sku="B001", boxes=3, units=6)
    ]
    assert report_b.errors == []


def test_p2_01_cli_and_importer_enforce_one_million_boxes_upper_bound_contract(
    tmp_path: Path,
) -> None:
    """P2-01: Independent end-to-end contract for 999_999, 1_000_000, and 1_000_001."""
    contract_file = tmp_path / "upper_bound_contract.jsonl"
    contract_file.write_text(
        '{"sku":"MAX999","boxes":999999}\n'
        '{"sku":"MAX1M","boxes":1000000}\n'
        '{"sku":"OVER1M","boxes":1000001}\n'
        '{"sku":"AFTER1","boxes":2}\n',
        encoding="utf-8",
        newline="\n",
    )

    report = import_replenishment_file(contract_file)
    assert report.succeeded_count == 3
    assert report.failed_count == 1
    assert report.records == [
        ReplenishmentRecord(
            line_number=1, sku="MAX999", boxes=999_999, units=1_999_998
        ),
        ReplenishmentRecord(
            line_number=2, sku="MAX1M", boxes=1_000_000, units=2_000_000
        ),
        ReplenishmentRecord(line_number=4, sku="AFTER1", boxes=2, units=4),
    ]
    assert [(e.line_number, e.code) for e in report.errors] == [
        (3, ImportErrorCode.INVALID_BOXES)
    ]

    cli_res = run_utf8_subprocess(
        [sys.executable, "-m", "examples.replenishment", str(contract_file)],
        REPO_ROOT,
    )
    assert cli_res.decode_error is None
    assert cli_res.returncode == 3
    payload: object = json.loads(cli_res.stdout)
    assert isinstance(payload, dict)
    assert payload["succeeded_count"] == 3
    assert payload["failed_count"] == 1
    assert payload["records"] == [
        {"line_number": 1, "sku": "MAX999", "boxes": 999_999, "units": 1_999_998},
        {"line_number": 2, "sku": "MAX1M", "boxes": 1_000_000, "units": 2_000_000},
        {"line_number": 4, "sku": "AFTER1", "boxes": 2, "units": 4},
    ]
    errors_field = payload["errors"]
    assert isinstance(errors_field, list)
    assert [
        (item["line_number"], item["code"])
        for item in errors_field
        if isinstance(item, dict)
    ] == [(3, "invalid_boxes")]


def test_cli_exit_codes_unicode_and_error_cases(tmp_path: Path) -> None:
    # Exit 2: mixed valid & invalid records
    mixed_res = run_utf8_subprocess(
        [sys.executable, "-m", "examples.replenishment", "examples/data/mixed.jsonl"],
        REPO_ROOT,
    )
    assert mixed_res.decode_error is None
    assert mixed_res.returncode == 3
    mixed_payload: object = json.loads(mixed_res.stdout)
    assert isinstance(mixed_payload, dict)
    assert mixed_payload["succeeded_count"] == 2
    assert mixed_payload["failed_count"] == 3
    assert mixed_payload["records"] == [
        {"line_number": 1, "sku": "A001", "boxes": 3, "units": 6},
        {"line_number": 3, "sku": "C003", "boxes": 2, "units": 4},
    ]
    errors_field = mixed_payload["errors"]
    assert isinstance(errors_field, list)
    assert [
        (item["line_number"], item["code"])
        for item in errors_field
        if isinstance(item, dict)
    ] == [
        (2, "invalid_boxes"),
        (4, "invalid_boxes"),
        (5, "invalid_boxes"),
    ]

    # Exit 0: valid Chinese + astral Unicode SKU even WITHOUT PYTHONUTF8/PYTHONIOENCODING
    unicode_file = tmp_path / "中文 补货.jsonl"
    unicode_file.write_text('{"sku":"补货-📦-𠀀","boxes":4}\n', encoding="utf-8")
    unicode_res = run_utf8_subprocess(
        [sys.executable, "-m", "examples.replenishment", str(unicode_file)],
        REPO_ROOT,
        enforce_python_utf8=False,
        remove_env_keys=("PYTHONUTF8", "PYTHONIOENCODING"),
    )
    assert unicode_res.decode_error is None
    assert unicode_res.returncode == 0
    unicode_payload: object = json.loads(unicode_res.stdout)
    assert isinstance(unicode_payload, dict)
    assert unicode_payload["succeeded_count"] == 1
    assert unicode_payload["failed_count"] == 0
    assert unicode_payload["records"] == [
        {"line_number": 1, "sku": "补货-📦-𠀀", "boxes": 4, "units": 8}
    ]

    # Exit 1: missing input file (even with Chinese filename & default encoding)
    missing_res = run_utf8_subprocess(
        [
            sys.executable,
            "-m",
            "examples.replenishment",
            str(tmp_path / "缺失 文件.jsonl"),
        ],
        REPO_ROOT,
        enforce_python_utf8=False,
        remove_env_keys=("PYTHONUTF8", "PYTHONIOENCODING"),
    )
    assert missing_res.decode_error is None
    assert missing_res.returncode == 1
    assert "failed to read input file" in missing_res.stderr

    # Exit 1: invalid UTF-8 input file
    bad_utf8 = tmp_path / "invalid_utf8.jsonl"
    bad_utf8.write_bytes(b"\xff\xfe\x00\x00not-utf8")
    bad_utf8_res = run_utf8_subprocess(
        [sys.executable, "-m", "examples.replenishment", str(bad_utf8)],
        REPO_ROOT,
    )
    assert bad_utf8_res.returncode == 1
    assert "failed to read input file" in bad_utf8_res.stderr

    # Exit 2: missing CLI argument (usage error)
    no_arg_res = run_utf8_subprocess(
        [sys.executable, "-m", "examples.replenishment"],
        REPO_ROOT,
    )
    assert no_arg_res.returncode == 2
