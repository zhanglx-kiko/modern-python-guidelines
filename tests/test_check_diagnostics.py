"""Unit, SSOT-mutation, config-fault, coverage, and AST-span tests for diagnostics."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

from tools._common import (
    REPO_ROOT,
    DiagnosticSpan,
    extract_symbol_source,
    find_call_argument_spans_in_function,
    find_fixture_spans,
    find_mutable_default_lines,
    find_mutable_default_spans,
    run_utf8_subprocess,
)
from tools.check_diagnostics import (
    ExpectedDiagnostic,
    classify_mypy_stderr,
    classify_ruff_stderr,
    evaluate_mypy_report,
    evaluate_ruff_report,
    find_unauthorized_ruff_configs,
    parse_ruff_json,
    run_diagnostic_checks,
    verify_mypy_config,
    verify_mypy_file_coverage,
    verify_ruff_config,
    verify_ruff_file_coverage,
)
from tools.generate import generate_artifacts


def _copy_isolated_repo(dest: Path) -> Path:
    for rel_dir in (
        "handbook",
        "examples",
        "fixtures",
        "tests",
        "generated",
        "tools",
        "skills",
    ):
        shutil.copytree(REPO_ROOT / rel_dir, dest / rel_dir)
    for rel_file in (
        "pyproject.toml",
        "LICENSE",
        "README.md",
        "README_EN.md",
        "HANDBOOK_VERSION",
    ):
        shutil.copy2(REPO_ROOT / rel_file, dest / rel_file)
    return dest


def _write_lf(path: Path, text: str) -> None:
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def _replace_once_strict(path: Path, old: str, new: str) -> None:
    """Replace `old` with `new` exactly once and assert the injection actually took effect."""
    text = path.read_text(encoding="utf-8")
    assert old in text, f"Fault injection target not found in {path}: {old!r}"
    updated = text.replace(old, new, 1)
    assert updated != text, f"Fault injection made no change in {path}"
    _write_lf(path, updated)


def _sync_rule_code_block(
    rule_path: Path,
    rel_py_path: str,
    symbol: str,
    repo_root: Path,
) -> None:
    """Synchronize a `<!-- sync-code: path#symbol -->` block in a temp rule file from AST."""
    _, _, fresh_src = extract_symbol_source(repo_root / rel_py_path, symbol)
    marker = f"<!-- sync-code: {rel_py_path}#{symbol} -->"
    text = rule_path.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"({re.escape(marker)}\n```python\n)(.*?)(\n```)",
        re.DOTALL,
    )
    updated, count = pattern.subn(
        lambda m: f"{m.group(1)}{fresh_src}{m.group(3)}", text, count=1
    )
    assert count == 1, f"sync-code marker {marker!r} not found in {rule_path}"
    _write_lf(rule_path, updated)


def _sample_ruff_expected() -> ExpectedDiagnostic:
    return ExpectedDiagnostic(
        owner_id="PY-FUN-001",
        kind="handbook-rule",
        tool="ruff",
        rel_path="fixtures/violations/mutable_default.py",
        code="B006",
        location="default_value",
        expected_spans=(
            DiagnosticSpan(
                start_line=6,
                start_byte_col=62,
                end_line=6,
                end_byte_col=64,
                start_char_col=62,
                end_char_col=64,
            ),
        ),
        symbol="collect_boxes_violation",
        expected_count=1,
    )


def _sample_mypy_expected() -> ExpectedDiagnostic:
    return ExpectedDiagnostic(
        owner_id="PY-TYP-001",
        kind="handbook-rule",
        tool="mypy",
        rel_path="fixtures/violations/wrong_argument.py",
        code="arg-type",
        location="call",
        expected_spans=(
            DiagnosticSpan(
                start_line=11,
                start_byte_col=27,
                end_line=11,
                end_byte_col=36,
                start_char_col=27,
                end_char_col=36,
            ),
        ),
        symbol="invoke_calculate_units_with_str->calculate_units",
        expected_count=1,
    )


def test_ruff_report_evaluator_accepts_exact_span_match() -> None:
    report = json.dumps(
        [
            {
                "filename": str(REPO_ROOT / "fixtures/violations/mutable_default.py"),
                "code": "B006",
                "message": "Do not use mutable data structures for parameter defaults",
                "location": {"row": 6, "column": 63},
                "end_location": {"row": 6, "column": 65},
            }
        ]
    )
    errors, findings = evaluate_ruff_report(
        1, report, "", [_sample_ruff_expected()], REPO_ROOT
    )
    assert errors == []
    assert len(findings) == 1
    assert findings[0].code == "B006"
    assert findings[0].end_column == 65


def test_ruff_report_evaluator_rejects_invalid_and_mismatched_reports() -> None:
    exp = [_sample_ruff_expected()]

    assert evaluate_ruff_report(1, "[]", "", exp, REPO_ROOT)[0]
    assert evaluate_ruff_report(1, "", "", exp, REPO_ROOT)[0]

    extra_json = json.dumps(
        [
            {
                "filename": "fixtures/violations/mutable_default.py",
                "code": "B006",
                "message": "mutable default",
                "location": {"row": 6, "column": 63},
                "end_location": {"row": 6, "column": 65},
            },
            {
                "filename": "fixtures/violations/wrong_argument.py",
                "code": "F401",
                "message": "unused import",
                "location": {"row": 5, "column": 8},
                "end_location": {"row": 5, "column": 12},
            },
        ]
    )
    errs_extra, _ = evaluate_ruff_report(1, extra_json, "", exp, REPO_ROOT)
    assert any("Unexpected extra diagnostic" in err for err in errs_extra)

    wrong_code_json = json.dumps(
        [
            {
                "filename": "fixtures/violations/mutable_default.py",
                "code": "B008",
                "message": "wrong code",
                "location": {"row": 6, "column": 63},
                "end_location": {"row": 6, "column": 65},
            }
        ]
    )
    errs_code, _ = evaluate_ruff_report(1, wrong_code_json, "", exp, REPO_ROOT)
    assert any("Missing expected diagnostic" in err for err in errs_code)

    wrong_line_json = json.dumps(
        [
            {
                "filename": "fixtures/violations/mutable_default.py",
                "code": "B006",
                "message": "wrong line",
                "location": {"row": 99, "column": 1},
                "end_location": {"row": 99, "column": 3},
            }
        ]
    )
    errs_line, _ = evaluate_ruff_report(1, wrong_line_json, "", exp, REPO_ROOT)
    assert any("Missing expected diagnostic" in err for err in errs_line)

    # Same line but wrong column (e.g., pointing at def header instead of `[]`)
    wrong_col_json = json.dumps(
        [
            {
                "filename": "fixtures/violations/mutable_default.py",
                "code": "B006",
                "message": "wrong col",
                "location": {"row": 6, "column": 1},
                "end_location": {"row": 6, "column": 10},
            }
        ]
    )
    errs_col, _ = evaluate_ruff_report(1, wrong_col_json, "", exp, REPO_ROOT)
    assert any("Missing expected diagnostic" in err for err in errs_col)

    errs_crash, _ = evaluate_ruff_report(2, "", "config error", exp, REPO_ROOT)
    assert any("Tool error or crash" in err for err in errs_crash)


def test_mypy_report_evaluator_separates_notes_and_rejects_failures() -> None:
    exp = [_sample_mypy_expected()]

    valid_jsonl = "\n".join(
        [
            json.dumps(
                {
                    "file": "fixtures/violations/wrong_argument.py",
                    "line": 11,
                    "column": 27,
                    "end_line": 11,
                    "end_column": 36,
                    "message": "Argument 1 has incompatible type",
                    "hint": None,
                    "code": "arg-type",
                    "severity": "error",
                }
            ),
            json.dumps(
                {
                    "file": "fixtures/violations/wrong_argument.py",
                    "line": 11,
                    "column": 1,
                    "end_line": 11,
                    "end_column": 1,
                    "message": "Informational note",
                    "hint": None,
                    "code": None,
                    "severity": "note",
                }
            ),
        ]
    )
    errs_ok, found_errors, found_notes = evaluate_mypy_report(
        1, valid_jsonl, "", exp, REPO_ROOT
    )
    assert errs_ok == []
    assert len(found_errors) == 1
    assert len(found_notes) == 1

    note_only = json.dumps(
        {
            "file": "fixtures/violations/wrong_argument.py",
            "line": 11,
            "column": 1,
            "message": "Only a note",
            "code": None,
            "severity": "note",
        }
    )
    assert any(
        "Empty error report" in e
        for e in evaluate_mypy_report(1, note_only, "", exp, REPO_ROOT)[0]
    )

    wrong_code = json.dumps(
        {
            "file": "fixtures/violations/wrong_argument.py",
            "line": 11,
            "column": 27,
            "end_line": 11,
            "end_column": 36,
            "message": "wrong code",
            "code": "return-value",
            "severity": "error",
        }
    )
    assert any(
        "Missing expected diagnostic" in e
        for e in evaluate_mypy_report(1, wrong_code, "", exp, REPO_ROOT)[0]
    )

    # Same line, wrong column (e.g., nested call inside calculate_units)
    wrong_col = json.dumps(
        {
            "file": "fixtures/violations/wrong_argument.py",
            "line": 11,
            "column": 37,
            "end_line": 11,
            "end_column": 46,
            "message": "nested arg error",
            "code": "arg-type",
            "severity": "error",
        }
    )
    errs_col, _, _ = evaluate_mypy_report(1, wrong_col, "", exp, REPO_ROOT)
    assert any("Missing expected diagnostic" in e for e in errs_col)
    assert any("Unexpected extra error diagnostic" in e for e in errs_col)

    # Extra error alongside expected error
    extra_err = valid_jsonl.splitlines()[0] + "\n" + wrong_col
    errs_extra, _, _ = evaluate_mypy_report(1, extra_err, "", exp, REPO_ROOT)
    assert any("Unexpected extra error diagnostic" in e for e in errs_extra)

    errs_crash, _, _ = evaluate_mypy_report(2, "", "blocker error", exp, REPO_ROOT)
    assert any("Tool error or crash" in err for err in errs_crash)


def test_p1_01_diagnostics_never_mutates_fixtures_or_artifacts_on_writable_configs(
    tmp_path: Path,
) -> None:
    """P1-01: Ruff fix/fix-only/output-file & mypy junit_xml/report fail pre-flight without writes."""
    for ruff_opt in (
        "fix = true",
        "fix-only = true",
        'output-file = "generated/rules.en.md"',
    ):
        tag = re.sub(r"[^a-zA-Z0-9]+", "_", ruff_opt).strip("_")
        repo = _copy_isolated_repo(tmp_path / f"ruff_{tag}")
        _replace_once_strict(
            repo / "pyproject.toml",
            "line-length = 88",
            f"line-length = 88\n{ruff_opt}",
        )
        wrong_arg = repo / "fixtures" / "violations" / "wrong_argument.py"
        _replace_once_strict(
            wrong_arg,
            "from __future__ import annotations\n",
            "from __future__ import annotations\n\nimport math\n",
        )
        rules_en = repo / "generated" / "rules.en.md"
        wrong_digest_before = hashlib.sha256(wrong_arg.read_bytes()).hexdigest()
        en_digest_before = hashlib.sha256(rules_en.read_bytes()).hexdigest()

        result = run_diagnostic_checks(repo, python_exe=sys.executable)

        assert not result.ok
        assert hashlib.sha256(wrong_arg.read_bytes()).hexdigest() == wrong_digest_before
        assert hashlib.sha256(rules_en.read_bytes()).hexdigest() == en_digest_before
        assert any("[Config][Read-Only]" in e for e in result.errors)

    # Also verify Ruff CLI --no-fix --no-fix-only directly overrides fix = true without writing
    direct_dir = tmp_path / "direct_ruff_nofix"
    direct_dir.mkdir()
    direct_cfg = direct_dir / "pyproject.toml"
    _write_lf(
        direct_cfg,
        '[tool.ruff]\ntarget-version = "py311"\nfix = true\n[tool.ruff.lint]\nselect = ["F"]\n',
    )
    sample_py = direct_dir / "unused.py"
    _write_lf(sample_py, "import math\n\nx = 1\n")
    direct_before = hashlib.sha256(sample_py.read_bytes()).hexdigest()
    direct_res = run_utf8_subprocess(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--no-cache",
            "--no-fix",
            "--no-fix-only",
            "--config",
            str(direct_cfg),
            str(sample_py),
        ],
        direct_dir,
    )
    assert direct_res.returncode == 1
    assert "F401" in direct_res.stdout
    assert hashlib.sha256(sample_py.read_bytes()).hexdigest() == direct_before

    # mypy junit_xml targeting generated/rules.en.md MUST abort BEFORE mypy runs
    repo_junit = _copy_isolated_repo(tmp_path / "mypy_junit_en")
    _replace_once_strict(
        repo_junit / "pyproject.toml",
        "warn_unreachable = true",
        'warn_unreachable = true\njunit_xml = "generated/rules.en.md"',
    )
    en_path = repo_junit / "generated" / "rules.en.md"
    en_before = hashlib.sha256(en_path.read_bytes()).hexdigest()
    res_junit = run_diagnostic_checks(repo_junit, python_exe=sys.executable)
    assert not res_junit.ok
    assert hashlib.sha256(en_path.read_bytes()).hexdigest() == en_before
    assert generate_artifacts(repo_junit, check=True) == []
    assert any(
        "[Config][Read-Only]" in e and "junit_xml" in e for e in res_junit.errors
    )

    # mypy *_report option MUST abort BEFORE mypy runs (no directory/files created)
    repo_rep = _copy_isolated_repo(tmp_path / "mypy_txt_report")
    _replace_once_strict(
        repo_rep / "pyproject.toml",
        "warn_unreachable = true",
        'warn_unreachable = true\ntxt_report = "generated/forbidden_mypy_report"',
    )
    res_rep = run_diagnostic_checks(repo_rep, python_exe=sys.executable)
    assert not res_rep.ok
    assert not (repo_rep / "generated" / "forbidden_mypy_report").exists()
    assert any("[Config][Read-Only]" in e and "txt_report" in e for e in res_rep.errors)


def test_ssot_b006_changed_to_b008_fails_even_after_regeneration(
    tmp_path: Path,
) -> None:
    """P1-01 (R1): Replacing B006 with B008 and regenerating still fails diagnostics."""
    repo = _copy_isolated_repo(tmp_path / "repo")
    _replace_once_strict(
        repo / "handbook" / "rules" / "PY-FUN-001.md",
        'codes = ["B006"]',
        'codes = ["B008"]',
    )
    assert generate_artifacts(repo, check=False) == []

    result = run_diagnostic_checks(repo, python_exe=sys.executable)
    assert not result.ok
    joined = "\n".join(result.errors)
    assert "code=B008" in joined
    assert "Unexpected extra diagnostic" in joined


def test_ssot_arg_type_changed_fails_even_after_regeneration(tmp_path: Path) -> None:
    """P1-01 (R1): Replacing arg-type with another code and regenerating fails."""
    repo = _copy_isolated_repo(tmp_path / "repo")
    _replace_once_strict(
        repo / "handbook" / "rules" / "PY-TYP-001.md",
        'codes = ["arg-type"]',
        'codes = ["return-value"]',
    )
    assert generate_artifacts(repo, check=False) == []

    result = run_diagnostic_checks(repo, python_exe=sys.executable)
    assert not result.ok
    assert any("code=return-value" in e for e in result.errors)


def test_ssot_bad_tool_missing_fixture_wrong_target_and_unconsumed(
    tmp_path: Path,
) -> None:
    """Invalid tool name, missing fixture, compliant target, wrong count/location fail."""
    # 1. Unsupported configured tool name
    repo1 = _copy_isolated_repo(tmp_path / "bad_tool")
    _replace_once_strict(
        repo1 / "handbook" / "rules" / "PY-FUN-001.md",
        'tool = "ruff"',
        'tool = "flake8"',
    )
    res1 = run_diagnostic_checks(repo1, python_exe=sys.executable)
    assert not res1.ok
    assert any("unsupported configured diagnostic tool" in e for e in res1.errors)

    # 2. Configured tool pointing at compliant example calculate_units
    repo2 = _copy_isolated_repo(tmp_path / "compliant_target")
    r2 = repo2 / "handbook" / "rules" / "PY-FUN-001.md"
    _replace_once_strict(
        r2,
        'diagnostic_fixture = "fixtures/violations/mutable_default.py"',
        'diagnostic_fixture = "examples/replenishment/importer.py"',
    )
    _replace_once_strict(
        r2,
        'diagnostic_symbol = "collect_boxes_violation"',
        'diagnostic_symbol = "calculate_units"',
    )
    res2 = run_diagnostic_checks(repo2, python_exe=sys.executable)
    assert not res2.ok
    assert any("fixtures/violations/" in e for e in res2.errors)

    # 3. Configured tool missing diagnostic_fixture
    repo3 = _copy_isolated_repo(tmp_path / "missing_fixture")
    r3 = repo3 / "handbook" / "rules" / "PY-FUN-001.md"
    orig_lines = r3.read_text(encoding="utf-8").splitlines()
    filtered_lines = [
        line for line in orig_lines if not line.startswith("diagnostic_fixture = ")
    ]
    assert len(filtered_lines) == len(orig_lines) - 1
    _write_lf(r3, "\n".join(filtered_lines) + "\n")
    res3 = run_diagnostic_checks(repo3, python_exe=sys.executable)
    assert not res3.ok
    assert any("diagnostic_fixture" in e for e in res3.errors)

    # 4. Wrong expected_count
    repo4 = _copy_isolated_repo(tmp_path / "wrong_count")
    _replace_once_strict(
        repo4 / "handbook" / "rules" / "PY-FUN-001.md",
        "expected_count = 1",
        "expected_count = 2",
    )
    res4 = run_diagnostic_checks(repo4, python_exe=sys.executable)
    assert not res4.ok
    assert any("expected_count=2" in e for e in res4.errors)

    # 5. Unconsumed configured mapping when runner set omits ruff
    res5 = run_diagnostic_checks(
        REPO_ROOT,
        python_exe=sys.executable,
        supported_tools=frozenset({"mypy"}),
    )
    assert not res5.ok
    assert any("unconsumed/unsupported tool 'ruff'" in e for e in res5.errors)

    # 6. Candidate tool mapping is distinguished from configured and does not break run
    repo6 = _copy_isolated_repo(tmp_path / "candidate_mapping")
    candidate_block = (
        "\n[[automation.tools]]\n"
        'tool = "future-contract-checker"\n'
        'codes = ["VAL001"]\n'
        'config_status = "candidate"\n'
        'scope_note_zh = "候选工具示例，尚未配置。"\n'
        'scope_note_en = "Candidate tool placeholder, not configured."\n'
    )
    _replace_once_strict(
        repo6 / "handbook" / "rules" / "PY-VAL-001.md",
        "\n[[examples.compliant]]",
        f"{candidate_block}\n[[examples.compliant]]",
    )
    assert generate_artifacts(repo6, check=False) == []
    res6 = run_diagnostic_checks(repo6, python_exe=sys.executable)
    assert res6.ok, res6.errors


def test_p1_03_config_allowlists_inverted_options_strict_optional_and_subdir_ruff(
    tmp_path: Path,
) -> None:
    """P1-03: Allowlist blocks inverted mypy flags, strict_optional=false, subdir Ruff configs."""
    assert classify_mypy_stderr(
        "pyproject.toml: [mypy]: disallow_any_generics: Not a boolean: maybe"
    )
    assert classify_mypy_stderr("LOG:  Found source: ok", verbose=True) == []
    assert classify_mypy_stderr(
        "LOG:  Found source: ok\npyproject.toml: [mypy]: Not a boolean: maybe",
        verbose=True,
    )
    assert classify_ruff_stderr("warning: deprecated setting")

    # 1. Controlled [tool.mypy] allowlist catches every weakening/typo/override cleanly
    mypy_faults: list[tuple[str, str, str]] = [
        (
            "bad_bool",
            'warn_unreachable = true\ndisallow_any_generics = "maybe"',
            "disallow_any_generics",
        ),
        (
            "sub_false",
            "warn_unreachable = true\ndisallow_any_generics = false",
            "disallow_any_generics",
        ),
        (
            "inv_allow_gen",
            "warn_unreachable = true\nallow_any_generics = true",
            "allow_any_generics",
        ),
        (
            "strict_opt_false",
            "warn_unreachable = true\nstrict_optional = false",
            "strict_optional",
        ),
        (
            "no_strict_opt",
            "warn_unreachable = true\nno_strict_optional = true",
            "no_strict_optional",
        ),
        (
            "typo_opt",
            "warn_unreachable = true\nwarn_unreachble = true",
            "warn_unreachble",
        ),
        (
            "ov_allow_gen",
            'warn_unreachable = true\n\n[[tool.mypy.overrides]]\nmodule = "examples.*"\nallow_any_generics = true',
            "overrides",
        ),
        (
            "ov_strict_opt",
            'warn_unreachable = true\n\n[[tool.mypy.overrides]]\nmodule = "examples.*"\nstrict_optional = false',
            "overrides",
        ),
        (
            "ov_disable_code",
            'warn_unreachable = true\n\n[[tool.mypy.overrides]]\nmodule = "examples.*"\ndisable_error_code = ["arg-type"]',
            "overrides",
        ),
    ]
    for tag, replacement, expected_token in mypy_faults:
        cfg_file = tmp_path / f"mypy_{tag}.toml"
        cfg_file.write_bytes((REPO_ROOT / "pyproject.toml").read_bytes())
        _replace_once_strict(cfg_file, "warn_unreachable = true", replacement)
        errs = verify_mypy_config(cfg_file)
        assert any(expected_token in e for e in errs), f"{tag}: {errs}"

    # strict = false + disallow_untyped_defs = true MUST fail
    cfg_weak = tmp_path / "mypy_strict_false.toml"
    cfg_weak.write_bytes((REPO_ROOT / "pyproject.toml").read_bytes())
    _replace_once_strict(
        cfg_weak, "strict = true", "strict = false\ndisallow_untyped_defs = true"
    )
    assert any(
        "[tool.mypy].strict must be true" in e for e in verify_mypy_config(cfg_weak)
    )

    # 2. Prove directly with real mypy subprocess that:
    # (a) bare list triggers type-arg & None arg triggers arg-type under real repo config,
    # (b) real mypy exit-0 stderr on warn_unreachble / Not a boolean is caught by evaluate_mypy_report.
    assert verify_mypy_config(REPO_ROOT / "pyproject.toml") == []
    probe_dir = tmp_path / "real_mypy_probe"
    probe_dir.mkdir()
    probe_py = probe_dir / "probe.py"
    _write_lf(
        probe_py,
        "def count_items(items: list) -> int:\n"
        "    return len(items)\n\n"
        "def calc(boxes: int) -> int:\n"
        "    return boxes * 2\n\n"
        "WRONG = calc(None)\n",
    )
    res_real = run_utf8_subprocess(
        [
            sys.executable,
            "-m",
            "mypy",
            "--config-file",
            str(REPO_ROOT / "pyproject.toml"),
            "--no-incremental",
            "--no-native-parser",
            "--output",
            "json",
            str(probe_py),
        ],
        probe_dir,
    )
    assert res_real.returncode == 1
    assert '"type-arg"' in res_real.stdout
    assert '"arg-type"' in res_real.stdout

    bad_stderr_cfg = probe_dir / "bad_stderr.toml"
    _write_lf(
        bad_stderr_cfg,
        '[tool.mypy]\npython_version = "3.11"\nstrict = true\n'
        "show_error_codes = true\nwarn_unreachable = true\n"
        'warn_unreachble = true\ndisallow_any_generics = "maybe"\n',
    )
    ok_py = probe_dir / "ok.py"
    _write_lf(ok_py, "def ok(x: int) -> int:\n    return x\n")
    res_stderr = run_utf8_subprocess(
        [
            sys.executable,
            "-m",
            "mypy",
            "--config-file",
            str(bad_stderr_cfg),
            "--no-incremental",
            "--no-native-parser",
            "-v",
            "--output",
            "json",
            str(ok_py),
        ],
        probe_dir,
    )
    assert res_stderr.returncode == 0
    stderr_eval_errs, _, _ = evaluate_mypy_report(
        res_stderr.returncode,
        res_stderr.stdout,
        res_stderr.stderr,
        [],
        probe_dir,
        verbose_stderr=True,
    )
    joined_stderr = "\n".join(stderr_eval_errs)
    assert "warn_unreachble" in joined_stderr
    assert "Not a boolean: maybe" in joined_stderr

    # 3. Ruff config allowlist: removing B006 and extend-exclude
    cfg_nob6 = tmp_path / "ruff_no_b006.toml"
    cfg_nob6.write_bytes((REPO_ROOT / "pyproject.toml").read_bytes())
    _replace_once_strict(cfg_nob6, ', "B006"', "")
    assert any("B006" in e for e in verify_ruff_config(cfg_nob6))

    repo_excl = _copy_isolated_repo(tmp_path / "ruff_exclude_counter")
    _replace_once_strict(
        repo_excl / "pyproject.toml",
        "line-length = 88",
        'line-length = 88\nextend-exclude = ["fixtures/counterexamples"]',
    )
    ce_file = repo_excl / "fixtures" / "counterexamples" / "runtime_validation_gaps.py"
    _replace_once_strict(
        ce_file,
        "from __future__ import annotations\n",
        "from __future__ import annotations\n\nimport math\n",
    )
    cov_errs, cov_scanned = verify_ruff_file_coverage(
        repo_excl,
        ("fixtures",),
        ["fixtures/counterexamples/runtime_validation_gaps.py"],
        python_exe=sys.executable,
    )
    assert any("runtime_validation_gaps.py" in e for e in cov_errs)
    assert all(p.endswith(".py") for p in cov_scanned)
    res_excl = run_diagnostic_checks(repo_excl, python_exe=sys.executable)
    assert not res_excl.ok
    assert any("extend-exclude" in e for e in res_excl.errors)

    # 4. Subdirectory Ruff configs (ruff.toml, .ruff.toml, nested pyproject.toml) rejected
    repo_sub_ruff = _copy_isolated_repo(tmp_path / "subdir_ruff_toml")
    _write_lf(
        repo_sub_ruff / "fixtures" / "counterexamples" / "ruff.toml",
        'extend = "../../pyproject.toml"\n\n[lint]\nignore = ["F401"]\n',
    )
    _replace_once_strict(
        repo_sub_ruff / "fixtures" / "counterexamples" / "runtime_validation_gaps.py",
        "from __future__ import annotations\n",
        "from __future__ import annotations\n\nimport math\n",
    )
    res_sub_ruff = run_diagnostic_checks(repo_sub_ruff, python_exe=sys.executable)
    assert not res_sub_ruff.ok
    assert any(
        "Unauthorized Ruff configuration file" in e
        and "fixtures/counterexamples/ruff.toml" in e
        for e in res_sub_ruff.errors
    )

    # Also test .ruff.toml and nested pyproject.toml with [tool.ruff] directly
    dot_dir = tmp_path / "dot_ruff"
    (dot_dir / "examples").mkdir(parents=True)
    _write_lf(dot_dir / "examples" / ".ruff.toml", '[lint]\nignore = ["F401"]\n')
    assert any(
        "examples/.ruff.toml" in e for e in find_unauthorized_ruff_configs(dot_dir)
    )
    nested_dir = tmp_path / "nested_pyproject"
    (nested_dir / "examples").mkdir(parents=True)
    _write_lf(
        nested_dir / "examples" / "pyproject.toml",
        '[tool.ruff.lint]\nignore = ["F401"]\n',
    )
    assert any(
        "examples/pyproject.toml" in e
        for e in find_unauthorized_ruff_configs(nested_dir)
    )

    # 5. mypy coverage rejects omitted file directly
    mypy_cov_errs, _ = verify_mypy_file_coverage(
        "LOG:  Found source:           BuildSource(path='fixtures\\\\__init__.py', module='fixtures')\n",
        REPO_ROOT,
        ["fixtures/__init__.py", "fixtures/counterexamples/runtime_validation_gaps.py"],
    )
    assert any("runtime_validation_gaps.py" in e for e in mypy_cov_errs)

    # 6. Extra unused `import math` in wrong_argument.py detected by full-fixtures Ruff
    repo_f401 = _copy_isolated_repo(tmp_path / "extra_f401")
    wrong_arg = repo_f401 / "fixtures" / "violations" / "wrong_argument.py"
    _replace_once_strict(
        wrong_arg,
        "from __future__ import annotations\n",
        "from __future__ import annotations\n\nimport math\n",
    )
    res_f401 = run_diagnostic_checks(repo_f401, python_exe=sys.executable)
    assert not res_f401.ok
    assert any("F401" in e and "wrong_argument.py" in e for e in res_f401.errors)

    # 7. Unregistered new violation file under fixtures/violations/ cannot slip through
    repo_unreg = _copy_isolated_repo(tmp_path / "unreg_fixture")
    _write_lf(
        repo_unreg / "fixtures" / "violations" / "unregistered_bad.py",
        "def bad(x: list[int] = []) -> list[int]:\n    return x\n",
    )
    res_unreg = run_diagnostic_checks(repo_unreg, python_exe=sys.executable)
    assert not res_unreg.ok
    assert any("unregistered_bad.py" in e for e in res_unreg.errors)


def test_p1_04_nested_call_same_line_multiline_cjk_and_location_kind(
    tmp_path: Path,
) -> None:
    """P1-04: Exact AST spans reject nested/sibling/wrong-location and handle CJK."""
    # 1. Nested call: outer calculate_units(_as_boxes(raw_boxes)) — error is on _as_boxes!
    repo_nested = _copy_isolated_repo(tmp_path / "nested_call")
    wrong_arg = repo_nested / "fixtures" / "violations" / "wrong_argument.py"
    new_wrong_code = (
        '"""Intentional nested-call fault injection fixture."""\n\n'
        "from __future__ import annotations\n\n"
        "from examples.replenishment.importer import calculate_units\n\n\n"
        "def _as_boxes(value: int) -> int:\n"
        "    return value\n\n\n"
        "def invoke_calculate_units_with_str() -> int:\n"
        '    """Pass a known str into inner _as_boxes while outer calculate_units gets int."""\n'
        '    raw_boxes: str = "3"\n'
        "    return calculate_units(_as_boxes(raw_boxes))\n"
    )
    _write_lf(wrong_arg, new_wrong_code)
    _sync_rule_code_block(
        repo_nested / "handbook" / "rules" / "PY-TYP-001.md",
        "fixtures/violations/wrong_argument.py",
        "invoke_calculate_units_with_str",
        repo_nested,
    )
    assert generate_artifacts(repo_nested, check=False) == []
    res_nested = run_diagnostic_checks(repo_nested, python_exe=sys.executable)
    assert not res_nested.ok
    assert any("Missing expected diagnostic" in e for e in res_nested.errors)
    assert any("Unexpected extra error diagnostic" in e for e in res_nested.errors)

    # 2. Same-line sibling call: calculate_units(1) + _as_boxes(raw_boxes)
    repo_sib = _copy_isolated_repo(tmp_path / "sibling_call")
    sib_code = (
        '"""Same-line sibling call fault injection."""\n\n'
        "from __future__ import annotations\n\n"
        "from examples.replenishment.importer import calculate_units\n\n\n"
        "def _as_boxes(value: int) -> int:\n"
        "    return value\n\n\n"
        "def invoke_calculate_units_with_str() -> int:\n"
        '    raw_boxes: str = "3"\n'
        "    return calculate_units(1) + _as_boxes(raw_boxes)\n"
    )
    _write_lf(repo_sib / "fixtures" / "violations" / "wrong_argument.py", sib_code)
    _sync_rule_code_block(
        repo_sib / "handbook" / "rules" / "PY-TYP-001.md",
        "fixtures/violations/wrong_argument.py",
        "invoke_calculate_units_with_str",
        repo_sib,
    )
    assert generate_artifacts(repo_sib, check=False) == []
    res_sib = run_diagnostic_checks(repo_sib, python_exe=sys.executable)
    assert not res_sib.ok
    assert any("Missing expected diagnostic" in e for e in res_sib.errors)

    # 3. Multiline call: direct target arg passes; nested multiline arg fails
    ml_ok = tmp_path / "ml_ok.py"
    _write_lf(
        ml_ok,
        "def outer(a: int, b: int) -> int:\n    return a + b\n\n"
        "def inner(x: int) -> int:\n    return x\n\n"
        "def caller_ok(raw: str) -> int:\n    return outer(\n        1,\n        raw,\n    )\n\n"
        "def caller_nested(raw: str) -> int:\n    return outer(\n        1,\n        inner(\n            raw,\n        ),\n    )\n",
    )
    ok_spans = find_call_argument_spans_in_function(ml_ok, "caller_ok", "outer")
    nested_spans = find_call_argument_spans_in_function(ml_ok, "caller_nested", "outer")
    # Run real mypy --no-native-parser on ml_ok.py
    mypy_cfg = tmp_path / "mypy_ml.toml"
    _write_lf(
        mypy_cfg,
        '[tool.mypy]\npython_version = "3.11"\nstrict = true\nshow_error_codes = true\n',
    )
    res_ml = run_utf8_subprocess(
        [
            sys.executable,
            "-m",
            "mypy",
            "--config-file",
            str(mypy_cfg),
            "--no-incremental",
            "--no-native-parser",
            "--output",
            "json",
            str(ml_ok),
        ],
        tmp_path,
    )
    exp_ml_ok = ExpectedDiagnostic(
        owner_id="TEST-ML-OK",
        kind="handbook-rule",
        tool="mypy",
        rel_path="ml_ok.py",
        code="arg-type",
        location="call",
        expected_spans=ok_spans,
        symbol="caller_ok->outer",
        expected_count=1,
    )
    exp_ml_nested = ExpectedDiagnostic(
        owner_id="TEST-ML-NESTED",
        kind="handbook-rule",
        tool="mypy",
        rel_path="ml_ok.py",
        code="arg-type",
        location="call",
        expected_spans=nested_spans,
        symbol="caller_nested->outer",
        expected_count=1,
    )
    errs_ml, _, _ = evaluate_mypy_report(
        res_ml.returncode,
        res_ml.stdout,
        res_ml.stderr,
        [exp_ml_ok, exp_ml_nested],
        tmp_path,
    )
    # caller_ok matches cleanly; caller_nested fails because inner(raw) != outer's direct arg
    assert not any("TEST-ML-OK" in e for e in errs_ml)
    assert any("TEST-ML-NESTED" in e for e in errs_ml)

    # 4. CJK column coordinate precision: real Ruff (1-based char col) & real mypy (0-based UTF-8 byte col)
    cjk_dir = tmp_path / "cjk_col"
    cjk_dir.mkdir()
    cjk_cfg = cjk_dir / "pyproject.toml"
    _write_lf(
        cjk_cfg,
        '[tool.ruff]\ntarget-version = "py311"\nline-length = 88\n'
        '[tool.ruff.lint]\nselect = ["B006"]\n'
        '[tool.mypy]\npython_version = "3.11"\nstrict = true\nshow_error_codes = true\n',
    )
    cjk_py = cjk_dir / "cjk_fixture.py"
    _write_lf(
        cjk_py,
        "def 补货_违例(数量: int, 清单: list[int] = []) -> list[int]:\n"
        "    清单.append(数量)\n"
        "    return 清单\n\n"
        "def outer(boxes: int) -> int:\n"
        "    return boxes * 2\n\n"
        "def inner(x: int) -> int:\n"
        "    return x\n\n"
        "def call_outer_cjk(中文参数: str) -> int:\n"
        '    _ = "中文前缀"; return outer(中文参数)\n\n'
        "def call_inner_cjk(中文参数: str) -> int:\n"
        '    _ = "中文前缀"; return outer(inner(中文参数))\n',
    )
    b006_spans = find_mutable_default_spans(cjk_py, "补货_违例")
    assert b006_spans[0].start_byte_col != b006_spans[0].start_char_col
    r_cjk = run_utf8_subprocess(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--no-cache",
            "--no-fix",
            "--no-fix-only",
            "--config",
            str(cjk_cfg),
            "--output-format",
            "json",
            str(cjk_py),
        ],
        cjk_dir,
    )
    errs_r_cjk, _ = evaluate_ruff_report(
        r_cjk.returncode,
        r_cjk.stdout,
        r_cjk.stderr,
        [
            ExpectedDiagnostic(
                owner_id="CJK-B006",
                kind="handbook-rule",
                tool="ruff",
                rel_path="cjk_fixture.py",
                code="B006",
                location="default_value",
                expected_spans=b006_spans,
                symbol="补货_违例",
                expected_count=1,
            )
        ],
        cjk_dir,
    )
    assert errs_r_cjk == []

    m_cjk = run_utf8_subprocess(
        [
            sys.executable,
            "-m",
            "mypy",
            "--config-file",
            str(cjk_cfg),
            "--no-incremental",
            "--no-native-parser",
            "--output",
            "json",
            str(cjk_py),
        ],
        cjk_dir,
    )
    outer_cjk_spans = find_call_argument_spans_in_function(
        cjk_py, "call_outer_cjk", "outer"
    )
    inner_wrong_spans = find_call_argument_spans_in_function(
        cjk_py, "call_inner_cjk", "outer"
    )
    errs_m_cjk, _, _ = evaluate_mypy_report(
        m_cjk.returncode,
        m_cjk.stdout,
        m_cjk.stderr,
        [
            ExpectedDiagnostic(
                owner_id="CJK-OUTER-OK",
                kind="handbook-rule",
                tool="mypy",
                rel_path="cjk_fixture.py",
                code="arg-type",
                location="call",
                expected_spans=outer_cjk_spans,
                symbol="call_outer_cjk->outer",
                expected_count=1,
            ),
            ExpectedDiagnostic(
                owner_id="CJK-NESTED-REJECT",
                kind="handbook-rule",
                tool="mypy",
                rel_path="cjk_fixture.py",
                code="arg-type",
                location="call",
                expected_spans=inner_wrong_spans,
                symbol="call_inner_cjk->outer",
                expected_count=1,
            ),
        ],
        cjk_dir,
    )
    assert not any("CJK-OUTER-OK" in e for e in errs_m_cjk)
    assert any("CJK-NESTED-REJECT" in e for e in errs_m_cjk)

    # 5. B006 mapped to wrong diagnostic_location = "def_header" is rejected
    repo_loc = _copy_isolated_repo(tmp_path / "b006_def_header")
    _replace_once_strict(
        repo_loc / "handbook" / "rules" / "PY-FUN-001.md",
        'diagnostic_location = "default_value"',
        'diagnostic_location = "def_header"',
    )
    assert generate_artifacts(repo_loc, check=True)
    res_loc = run_diagnostic_checks(repo_loc, python_exe=sys.executable)
    assert not res_loc.ok
    assert any(
        "requires diagnostic_location in ['default_value']" in e for e in res_loc.errors
    )


def test_multiline_mutable_default_ast_precision(tmp_path: Path) -> None:
    """AST locator pinpoints the exact default expression line on multiline defs."""
    sample = tmp_path / "multiline.py"
    _write_lf(
        sample,
        "\n".join(
            [
                "def collect(",
                "    quantity: int,",
                "    items: list[int] = [],",
                ") -> list[int]:",
                "    items.append(quantity)",
                "    return items",
                "",
            ]
        ),
    )
    assert find_mutable_default_lines(sample, "collect") == (3,)
    spans = find_mutable_default_spans(sample, "collect")
    assert len(spans) == 1
    assert spans[0].start_line == 3
    assert spans[0].ruff_start_col == 24
    assert spans[0].ruff_end_col == 26


def test_p2_03_same_name_attribute_call_cannot_masquerade_as_direct_call(
    tmp_path: Path,
) -> None:
    """P2-03: Other.calculate_units(raw_boxes) is never attributed to calculate_units."""
    # 1. Direct call is valid (calculate_units(1)) while Other.calculate_units(raw_boxes) fails mypy
    repo_both = _copy_isolated_repo(tmp_path / "same_name_attr_with_direct")
    code_both = (
        '"""Fault injection: valid direct call + invalid same-name attribute call."""\n\n'
        "from __future__ import annotations\n\n"
        "from examples.replenishment.importer import calculate_units\n\n\n"
        "class Other:\n"
        "    @staticmethod\n"
        "    def calculate_units(boxes: int) -> int:\n"
        "        return boxes * 2\n\n\n"
        "def invoke_calculate_units_with_str() -> int:\n"
        '    raw_boxes: str = "3"\n'
        "    _ = calculate_units(1)\n"
        "    return Other.calculate_units(raw_boxes)\n"
    )
    _write_lf(
        repo_both / "fixtures" / "violations" / "wrong_argument.py",
        code_both,
    )
    _sync_rule_code_block(
        repo_both / "handbook" / "rules" / "PY-TYP-001.md",
        "fixtures/violations/wrong_argument.py",
        "invoke_calculate_units_with_str",
        repo_both,
    )
    assert generate_artifacts(repo_both, check=False) == []
    res_both = run_diagnostic_checks(repo_both, python_exe=sys.executable)
    assert not res_both.ok
    assert any("Missing expected diagnostic" in e for e in res_both.errors)
    assert any("Unexpected extra error diagnostic" in e for e in res_both.errors)

    # 2. Only Other.calculate_units(raw_boxes) with NO direct call -> rejected at AST lookup & generate
    repo_only = _copy_isolated_repo(tmp_path / "same_name_attr_only")
    code_only = code_both.replace("    _ = calculate_units(1)\n", "", 1)
    assert "_ = calculate_units(1)" not in code_only
    _write_lf(
        repo_only / "fixtures" / "violations" / "wrong_argument.py",
        code_only,
    )
    _sync_rule_code_block(
        repo_only / "handbook" / "rules" / "PY-TYP-001.md",
        "fixtures/violations/wrong_argument.py",
        "invoke_calculate_units_with_str",
        repo_only,
    )
    gen_errs = generate_artifacts(repo_only, check=True)
    assert any("Direct call to 'calculate_units' not found" in e for e in gen_errs)
    res_only = run_diagnostic_checks(repo_only, python_exe=sys.executable)
    assert not res_only.ok
    assert any(
        "Direct call to 'calculate_units' not found" in e for e in res_only.errors
    )

    # 3. Dotted/non-identifier diagnostic_callee is rejected explicitly
    with pytest.raises(ValueError, match="simple Python identifier"):
        find_call_argument_spans_in_function(
            repo_both / "fixtures" / "violations" / "wrong_argument.py",
            "invoke_calculate_units_with_str",
            "Other.calculate_units",
        )


def test_r4_env_overrides_rejected_by_diagnostics_and_stripped_in_subprocess(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R4-B: Reject RUFF_*/MYPY_CACHE_DIR pre-flight and strip them in child subprocesses."""
    repo = _copy_isolated_repo(tmp_path / "secret_parent_token" / "repo")
    shutil.copy2(REPO_ROOT / "uv.lock", repo / "uv.lock")
    lock_path = repo / "uv.lock"
    en_path = repo / "generated" / "rules.en.md"
    lock_before = hashlib.sha256(lock_path.read_bytes()).hexdigest()
    en_before = hashlib.sha256(en_path.read_bytes()).hexdigest()

    # 1. Entrypoint pre-flight rejects RUFF_OUTPUT_FILE, RUFF_OUTPUT_FORMAT,
    #    RUFF_CACHE_DIR, and MYPY_CACHE_DIR without echoing raw host paths.
    for key, val in (
        ("RUFF_OUTPUT_FILE", str(lock_path)),
        ("RUFF_OUTPUT_FILE", str(en_path)),
        ("RUFF_OUTPUT_FORMAT", "github"),
        ("RUFF_CACHE_DIR", str(tmp_path / "secret_parent_token" / "rcache")),
        ("MYPY_CACHE_DIR", str(tmp_path / "secret_parent_token" / "mcache")),
    ):
        with monkeypatch.context() as mp:
            mp.setenv(key, val)
            res = run_diagnostic_checks(repo, python_exe=sys.executable)
            assert not res.ok
            joined = "\n".join(res.errors)
            assert "[Env][Read-Only]" in joined
            assert key in joined
            assert "secret_parent_token" not in joined
            assert hashlib.sha256(lock_path.read_bytes()).hexdigest() == lock_before
            assert hashlib.sha256(en_path.read_bytes()).hexdigest() == en_before

    # 2. Direct test-spawned Ruff subprocess via run_utf8_subprocess strips
    #    RUFF_OUTPUT_FILE and RUFF_OUTPUT_FORMAT so JSON stdout stays parseable
    #    and formal files are never overwritten.
    with monkeypatch.context() as mp:
        mp.setenv("RUFF_OUTPUT_FILE", str(lock_path))
        mp.setenv("RUFF_OUTPUT_FORMAT", "github")
        mp.setenv("RUFF_CACHE_DIR", str(tmp_path / "forbidden_cache"))
        sub_res = run_utf8_subprocess(
            [
                sys.executable,
                "-m",
                "ruff",
                "check",
                "--no-cache",
                "--no-fix",
                "--no-fix-only",
                "--config",
                str(repo / "pyproject.toml"),
                "--output-format",
                "json",
                "fixtures/violations/mutable_default.py",
            ],
            repo,
        )
        assert sub_res.decode_error is None
        assert sub_res.returncode == 1
        findings = parse_ruff_json(sub_res.stdout)
        assert len(findings) == 1
        assert findings[0].code == "B006"
        assert hashlib.sha256(lock_path.read_bytes()).hexdigest() == lock_before
        assert not (tmp_path / "forbidden_cache").exists()


def test_ruff_distinct_sites_require_complete_locations(tmp_path: Path) -> None:
    code = (
        "def translate():\n"
        "    try: parse()\n"
        "    except TypeError: raise Error('一')\n"
        "    except ValueError: raise Error('二')\n"
        "    except OSError: raise Error() from None\n"
        "    raise Error()\n"
    )
    path = tmp_path / "sample.py"
    _write_lf(path, code)
    spans = find_fixture_spans(path, "translate", "raise_without_from")
    assert [s.start_line for s in spans] == [3, 4]
    expected = ExpectedDiagnostic(
        owner_id="sample",
        kind="handbook-rule",
        tool="ruff",
        rel_path="sample.py",
        code="B904",
        location="raise_without_from",
        expected_spans=spans,
        symbol="translate",
        expected_count=2,
    )
    first: dict[str, object] = {
        "filename": str(path),
        "code": "B904",
        "message": "cause",
        "location": {"row": 3, "column": 23},
        "end_location": {"row": 3, "column": 39},
    }
    second: dict[str, object] = {
        **first,
        "location": {"row": 4, "column": 24},
        "end_location": {"row": 4, "column": 40},
    }

    def issues(*reports: dict[str, object]) -> list[str]:
        return evaluate_ruff_report(1, json.dumps(reports), "", [expected], tmp_path)[0]

    assert not issues(second, first)
    assert issues(first, first)
    assert issues(second, second)
    assert issues(first, {**second, "end_location": None})
    assert issues(first, {**second, "end_location": {"row": 4, "column": 42}})


def test_fixture_diagnostics_respect_lexical_scope_and_import_source(
    tmp_path: Path,
) -> None:
    path = tmp_path / "scope.py"
    _write_lf(
        path,
        """from math import *

def owner(items):
    for sku in items:
        def fixed(sku=sku):
            return sku

        def deferred():
            return f"门店{sku}"

    def inner():
        try: return datetime.now()
        except Exception: raise Error()

    return datetime.now(UTC)
""",
    )
    spans = find_fixture_spans(path, "owner", "loop_capture")
    assert [(s.start_line, s.ruff_start_col, s.ruff_end_col) for s in spans] == [
        (9, 25, 28)
    ]
    assert [s.start_line for s in find_fixture_spans(path, "math", "star_import")] == [
        1
    ]
    for owner, location in (
        ("other", "star_import"),
        ("owner", "naive_now"),
        ("owner", "raise_without_from"),
        ("inner", "naive_now"),
    ):
        with pytest.raises(KeyError):
            find_fixture_spans(path, owner, location)
