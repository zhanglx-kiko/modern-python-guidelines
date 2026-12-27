"""Regression tests for P1-01 (read-only Ruff), P1-02 (pytest audit), P2-01 (docs/encoding)."""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest

from tools._common import (
    REPO_ROOT,
    build_utf8_python_env,
    redact_env_value,
    run_utf8_subprocess,
    sanitize_console_text,
)
from tools._docs_check import verify_docs_contracts
from tools._pytest_audit_plugin import (
    discover_expected_tests,
    evaluate_pytest_audit,
    validate_external_pytest_addopts,
    validate_pytest_extra_args,
    verify_pytest_config,
)
from tools._rules import TestRef
from tools.verify import (
    _run_mypy_isolated,
    _run_ruff_check_readonly,
    _run_ruff_format_check,
    preflight_tool_config_and_env,
    run_all_checks,
    run_audited_pytest,
)


def _write_lf(path: Path, text: str) -> None:
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def _replace_once_strict(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"Target not found in {path}: {old!r}"
    updated = text.replace(old, new, 1)
    assert updated != text
    _write_lf(path, updated)


def _run_mini_pytest(
    tmp_path: Path,
    test_source: str,
    *,
    extra_args: tuple[str, ...] = (),
    pyproject_extra: str = "",
    conftest_source: str | None = None,
    check_ast_discovery: bool = True,
) -> tuple[list[str], int, Path]:
    """Run an isolated mini pytest suite with the real audit plugin (no recursion)."""
    proj = tmp_path / "mini_proj"
    proj.mkdir(parents=True, exist_ok=True)
    (proj / "tests").mkdir(exist_ok=True)
    _write_lf(
        proj / "pyproject.toml",
        "[tool.pytest.ini_options]\n"
        'testpaths = ["tests"]\n'
        'pythonpath = ["."]\n'
        f"{pyproject_extra}\n",
    )
    _write_lf(proj / "tests" / "test_mini.py", test_source)
    if conftest_source is not None:
        _write_lf(proj / "tests" / "conftest.py", conftest_source)
    report_path = tmp_path / "audit.json"
    cache_path = tmp_path / "pcache"
    res = run_utf8_subprocess(
        [
            sys.executable,
            "-m",
            "pytest",
            "-c",
            str(proj / "pyproject.toml"),
            "-o",
            f"cache_dir={cache_path}",
            "-p",
            "tools._pytest_audit_plugin",
            f"--audit-report={report_path}",
            *extra_args,
        ],
        proj,
        env=build_utf8_python_env(
            extra_env={"PYTHONPATH": str(REPO_ROOT)},
            remove_keys=("PYTEST_ADDOPTS", "PYTEST_PLUGINS"),
        ),
    )
    expected_tests = discover_expected_tests(proj) if check_ast_discovery else []
    errs, _ = evaluate_pytest_audit(
        report_path,
        res.returncode,
        expected_tests=expected_tests,
        required_test_refs=[
            TestRef(
                path="tests/test_mini.py",
                symbol="test_core_ok",
                description_zh="core test",
            )
        ],
        core_test_files=["tests/test_mini.py"],
    )
    cfg_errs = verify_pytest_config(proj / "pyproject.toml")
    return [*cfg_errs, *errs], res.returncode, report_path


def test_p1_01_readonly_preflight_blocks_ruff_mypy_and_pytest_file_writes(
    tmp_path: Path,
) -> None:
    """P1-01: Unsafe Ruff, mypy, and pytest output configs abort BEFORE writing formal files."""
    # 1. Ruff fix=true, fix-only=true, output-file & subdir ruff.toml abort pre-flight
    for ruff_opt in ("fix = true", "fix-only = true", 'output-file = "uv.lock"'):
        tag = (
            ruff_opt.replace(" ", "_")
            .replace("=", "_")
            .replace('"', "")
            .replace(".", "_")
        )
        repo = tmp_path / f"ruff_{tag}"
        for rel_dir in ("examples", "tools", "tests", "fixtures"):
            shutil.copytree(REPO_ROOT / rel_dir, repo / rel_dir)
        for rel_file in ("pyproject.toml", "uv.lock"):
            shutil.copy2(REPO_ROOT / rel_file, repo / rel_file)

        _replace_once_strict(
            repo / "pyproject.toml",
            "line-length = 88",
            f"line-length = 88\n{ruff_opt}",
        )
        importer = repo / "examples" / "replenishment" / "importer.py"
        _replace_once_strict(
            importer,
            "from __future__ import annotations\n",
            "from __future__ import annotations\n\nimport math\n",
        )
        imp_before = hashlib.sha256(importer.read_bytes()).hexdigest()
        lock_before = hashlib.sha256((repo / "uv.lock").read_bytes()).hexdigest()

        outcome = _run_ruff_check_readonly(repo)
        fmt_outcome = _run_ruff_format_check(repo)
        assert not outcome.passed
        assert not fmt_outcome.passed
        assert hashlib.sha256(importer.read_bytes()).hexdigest() == imp_before
        assert (
            hashlib.sha256((repo / "uv.lock").read_bytes()).hexdigest() == lock_before
        )
        assert "[Config][Read-Only]" in outcome.detail

    # 2. mypy junit_xml = "uv.lock" & txt_report abort BEFORE mypy starts
    repo_mypy = tmp_path / "mypy_junit_lock"
    for rel_dir in ("examples", "tools", "tests"):
        shutil.copytree(REPO_ROOT / rel_dir, repo_mypy / rel_dir)
    for rel_file in ("pyproject.toml", "uv.lock"):
        shutil.copy2(REPO_ROOT / rel_file, repo_mypy / rel_file)
    _replace_once_strict(
        repo_mypy / "pyproject.toml",
        "warn_unreachable = true",
        'warn_unreachable = true\njunit_xml = "uv.lock"\ntxt_report = "forbidden_txt"',
    )
    lock_before = hashlib.sha256((repo_mypy / "uv.lock").read_bytes()).hexdigest()
    mypy_out = _run_mypy_isolated(repo_mypy)
    assert not mypy_out.passed
    assert (
        hashlib.sha256((repo_mypy / "uv.lock").read_bytes()).hexdigest() == lock_before
    )
    assert not (repo_mypy / "forbidden_txt").exists()
    assert "[Config][Read-Only]" in mypy_out.detail

    # 3. pytest project addopts / log_file & external PYTEST_ADDOPTS junitxml abort pre-flight
    repo_pt = tmp_path / "pytest_junit_lock"
    for rel_dir in ("handbook", "examples", "fixtures", "tests"):
        shutil.copytree(REPO_ROOT / rel_dir, repo_pt / rel_dir)
    for rel_file in ("pyproject.toml", "uv.lock"):
        shutil.copy2(REPO_ROOT / rel_file, repo_pt / rel_file)
    lock_pt_before = hashlib.sha256((repo_pt / "uv.lock").read_bytes()).hexdigest()

    # External PYTEST_ADDOPTS --junitxml / --junit-xml / --log-file
    for bad_env in (
        "--junitxml=uv.lock",
        "--junit-xml uv.lock",
        "--log-file=uv.lock",
    ):
        ext_out = run_audited_pytest(repo_pt, external_addopts=bad_env)
        assert not ext_out.passed
        assert "[pytest][Read-Only]" in ext_out.detail
        assert (
            hashlib.sha256((repo_pt / "uv.lock").read_bytes()).hexdigest()
            == lock_pt_before
        )

    # Project addopts with --junitxml=uv.lock
    _replace_once_strict(
        repo_pt / "pyproject.toml",
        'addopts = ["-ra", "--strict-markers", "--strict-config"]',
        'addopts = ["-ra", "--strict-markers", "--strict-config", "--junitxml=uv.lock"]',
    )
    proj_out = run_audited_pytest(repo_pt, external_addopts="")
    assert not proj_out.passed
    assert "[pytest][Read-Only]" in proj_out.detail
    assert (
        hashlib.sha256((repo_pt / "uv.lock").read_bytes()).hexdigest() == lock_pt_before
    )

    # Project ini log_file = "uv.lock"
    _replace_once_strict(
        repo_pt / "pyproject.toml",
        'addopts = ["-ra", "--strict-markers", "--strict-config", "--junitxml=uv.lock"]',
        'addopts = ["-ra", "--strict-markers", "--strict-config"]\nlog_file = "uv.lock"',
    )
    log_out = run_audited_pytest(repo_pt, external_addopts="")
    assert not log_out.passed
    assert "[pytest config][Read-Only]" in log_out.detail
    assert (
        hashlib.sha256((repo_pt / "uv.lock").read_bytes()).hexdigest() == lock_pt_before
    )


def test_pytest_audit_accepts_real_passing_execution(tmp_path: Path) -> None:
    errs, rc, _ = _run_mini_pytest(
        tmp_path,
        "def test_core_ok() -> None:\n    assert 1 + 1 == 2\n",
    )
    assert rc == 0
    assert errs == []


def test_pytest_audit_rejects_collect_only_and_env_addopts(tmp_path: Path) -> None:
    # 1. Direct --collect-only flag
    errs_co, rc_co, _ = _run_mini_pytest(
        tmp_path / "co",
        "def test_core_ok() -> None:\n    assert True\n",
        extra_args=("--collect-only",),
    )
    assert rc_co == 0
    assert any("--collect-only" in e for e in errs_co)
    assert any("Zero tests executed" in e for e in errs_co)

    # 2. --collect-only inside pyproject.toml addopts
    errs_cfg, _, _ = _run_mini_pytest(
        tmp_path / "cfg_co",
        "def test_core_ok() -> None:\n    assert True\n",
        pyproject_extra='addopts = ["--collect-only"]',
    )
    assert any("--collect-only" in e for e in errs_cfg)

    # 3. External PYTEST_ADDOPTS (--collect-only, -o, positional target, --junitxml) rejected
    assert validate_external_pytest_addopts("--collect-only")
    assert validate_external_pytest_addopts("-o python_functions=test_foo")
    assert validate_external_pytest_addopts("tests/test_rule_py_typ_001.py")
    assert validate_external_pytest_addopts("--junitxml=report.xml")
    outcome = run_audited_pytest(
        REPO_ROOT,
        external_addopts="--collect-only",
    )
    assert not outcome.passed
    assert "PYTEST_ADDOPTS" in outcome.detail


def test_p1_02_rejects_custom_discovery_teardown_skip_teardown_error_and_param_omission(
    tmp_path: Path,
) -> None:
    """P1-02: Catch hidden python_functions filter, teardown skip/error, param drop."""
    # 1. Custom python_functions hiding test_cli_exit_codes_unicode_and_error_cases
    errs_disc, rc_disc, _ = _run_mini_pytest(
        tmp_path / "custom_discovery",
        "def test_core_ok() -> None:\n    assert True\n\n"
        "def test_cli_exit_codes_unicode_and_error_cases() -> None:\n    assert False\n",
        pyproject_extra='python_functions = ["test_[!c]*", "test_c[!l]*"]',
    )
    assert rc_disc == 0  # pytest itself falsely exited 0 after hiding the failing test!
    assert any("Unauthorized discovery override" in e for e in errs_disc)
    assert any("test_cli_exit_codes_unicode_and_error_cases" in e for e in errs_disc)

    # 2. Setup skip
    errs_setup_skip, _, _ = _run_mini_pytest(
        tmp_path / "setup_skip",
        "import pytest\n\n@pytest.mark.skip(reason='skip in setup')\n"
        "def test_core_ok() -> None:\n    assert True\n",
    )
    assert any("skipped" in e for e in errs_setup_skip)

    # 3. Call skip
    errs_call_skip, _, _ = _run_mini_pytest(
        tmp_path / "call_skip",
        "import pytest\n\ndef test_core_ok() -> None:\n    pytest.skip('skip in call')\n",
    )
    assert any("skipped" in e for e in errs_call_skip)

    # 4. Teardown skip (pytest reports 1 passed, 1 skipped with exit 0!)
    errs_td_skip, rc_td_skip, _ = _run_mini_pytest(
        tmp_path / "td_skip",
        "import pytest\n\n"
        "@pytest.fixture\n"
        "def cleanup_skip():\n"
        "    yield 1\n"
        "    pytest.skip('did not run cleanup checks')\n\n"
        "def test_core_ok(cleanup_skip: int) -> None:\n"
        "    assert cleanup_skip == 1\n",
    )
    assert rc_td_skip == 0
    assert any("teardown skip" in e for e in errs_td_skip)
    assert any("teardown=1" in e for e in errs_td_skip)

    # 5. Teardown error
    errs_td_err, _, _ = _run_mini_pytest(
        tmp_path / "td_err",
        "import pytest\n\n"
        "@pytest.fixture\n"
        "def cleanup_boom():\n"
        "    yield 1\n"
        "    raise RuntimeError('teardown failure')\n\n"
        "def test_core_ok(cleanup_boom: int) -> None:\n"
        "    assert cleanup_boom == 1\n",
    )
    assert any("teardown error" in e for e in errs_td_err)

    # 6. Parametrized test partial omission (only 1 of 3 cases executed via -k)
    errs_param, _, _ = _run_mini_pytest(
        tmp_path / "param_drop",
        "import pytest\n\n"
        "@pytest.mark.parametrize('val', [1, 2, 3])\n"
        "def test_core_ok(val: int) -> None:\n"
        "    assert val > 0\n",
        extra_args=("-k", "test_core_ok[1]"),
    )
    assert any(
        "passed only 1 distinct case(s), expected at least 3" in e for e in errs_param
    )
    assert any("deselected" in e for e in errs_param)


def test_p1_02_rejects_duplicate_parametrized_node_and_tampered_audit_lists(
    tmp_path: Path,
) -> None:
    """P1-02 (R3): Reject duplicate param substitution & empty/mismatched audit lists."""
    # 1. Real failing 1_000_000 boundary hidden by trylast hook substituting [2] for [1000000]
    param_test_src = (
        "import pytest\n\n"
        "@pytest.mark.parametrize('boxes', [1, 2, 3, 50, 10_000, 1_000_000])\n"
        "def test_core_ok(boxes: int) -> None:\n"
        "    assert 1 <= boxes < 1_000_000\n"
    )
    conftest_dup = (
        "import pytest\n\n"
        "@pytest.hookimpl(trylast=True)\n"
        "def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:\n"
        "    by_id = {item.nodeid: item for item in items}\n"
        "    for idx, item in enumerate(items):\n"
        "        if item.nodeid.endswith('[1000000]'):\n"
        "            items[idx] = by_id[item.nodeid.replace('[1000000]', '[2]')]\n"
    )
    errs_dup, rc_dup, _ = _run_mini_pytest(
        tmp_path / "dup_param_bug",
        param_test_src,
        conftest_source=conftest_dup,
    )
    assert rc_dup == 0  # pytest falsely passed because [1000000] was swapped with [2]
    joined_dup = "\n".join(errs_dup)
    assert "Duplicate full nodeid(s)" in joined_dup
    assert "mutated during collection hooks" in joined_dup
    assert "passed only 5 distinct case(s), expected at least 6" in joined_dup

    # 2. Tampering a genuine passing 6-case audit report must always fail
    good_src = param_test_src.replace("< 1_000_000", "<= 1_000_000")
    errs_good, rc_good, good_report = _run_mini_pytest(tmp_path / "good_6", good_src)
    assert rc_good == 0
    assert errs_good == []
    base_data: dict[str, object] = json.loads(good_report.read_text(encoding="utf-8"))

    # (a) Clear collected_nodeids while keeping counts & passed_nodeids
    p_clear_col = tmp_path / "clear_collected.json"
    d_clear_col = dict(base_data, collected_nodeids=[])
    _write_lf(p_clear_col, json.dumps(d_clear_col) + "\n")
    errs_cc, _ = evaluate_pytest_audit(p_clear_col, 0)
    assert any("collected_nodeids length" in e for e in errs_cc)

    # (b) Clear executed_nodeids while keeping counts & passed_nodeids
    p_clear_exec = tmp_path / "clear_executed.json"
    d_clear_exec = dict(base_data, executed_nodeids=[])
    _write_lf(p_clear_exec, json.dumps(d_clear_exec) + "\n")
    errs_ce, _ = evaluate_pytest_audit(p_clear_exec, 0)
    assert any("executed_nodeids length" in e for e in errs_ce)

    # (c) Same count (6) but executed_nodeids contains a different full nodeid
    p_mismatch = tmp_path / "mismatch_nodeid.json"
    raw_exec = base_data["executed_nodeids"]
    assert isinstance(raw_exec, list)
    swapped_exec = [*raw_exec[:-1], "tests/test_mini.py::test_core_ok[999]"]
    d_mismatch = dict(base_data, executed_nodeids=swapped_exec)
    _write_lf(p_mismatch, json.dumps(d_mismatch) + "\n")
    errs_mm, _ = evaluate_pytest_audit(p_mismatch, 0)
    assert any("Executed full nodeids diverge" in e for e in errs_mm)

    # (d) Count mismatch against nodeid list length
    p_cnt = tmp_path / "bad_count.json"
    d_cnt = dict(base_data, collected_count=7, executed_count=7, passed_count=7)
    _write_lf(p_cnt, json.dumps(d_cnt) + "\n")
    errs_cnt, _ = evaluate_pytest_audit(p_cnt, 0)
    assert any("Audit internal inconsistency" in e for e in errs_cnt)


def test_pytest_audit_rejects_zero_filtered_failed_setup_and_corrupt_report(
    tmp_path: Path,
) -> None:
    # Zero collected
    errs_zero, _, _ = _run_mini_pytest(tmp_path / "zero", "# no tests here\n")
    assert any("Zero tests collected" in e for e in errs_zero)

    # Filtered core test via -k
    errs_filt, _, _ = _run_mini_pytest(
        tmp_path / "filt",
        "def test_core_ok() -> None:\n    assert True\n\ndef test_other() -> None:\n    assert True\n",
        extra_args=("-k", "test_other"),
    )
    assert any("deselected" in e or "not executed" in e for e in errs_filt)

    # Real assertion failure
    errs_fail, _, _ = _run_mini_pytest(
        tmp_path / "fail",
        "def test_core_ok() -> None:\n    assert 1 == 2\n",
    )
    assert any("failed" in e for e in errs_fail)

    # Fixture setup error
    errs_setup, _, _ = _run_mini_pytest(
        tmp_path / "setup",
        "import pytest\n\n@pytest.fixture\ndef broken() -> int:\n    raise RuntimeError('boom')\n\n"
        "def test_core_ok(broken: int) -> None:\n    assert broken == 1\n",
    )
    assert any("setup error" in e for e in errs_setup)

    # Missing report file
    errs_missing, _ = evaluate_pytest_audit(tmp_path / "nonexistent.json", 0)
    assert any("not created" in e for e in errs_missing)

    # Malformed report file
    bad_json = tmp_path / "corrupt.json"
    _write_lf(bad_json, "{not-json")
    errs_bad, _ = evaluate_pytest_audit(bad_json, 0)
    assert any("invalid JSON" in e for e in errs_bad)


def test_subprocess_utf8_decoder_reports_clean_error_without_attribute_error() -> None:
    """Non-UTF-8 child output reports decode_error instead of AttributeError."""
    res = run_utf8_subprocess(
        [sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'\\xff\\xfe')"],
        REPO_ROOT,
    )
    assert res.returncode == 0
    assert res.decode_error is not None
    assert "UTF-8 decode error" in res.decode_error
    assert res.stdout == ""


def _copy_docs_repo(dest: Path) -> Path:
    for rel_dir in ("handbook", "examples", "fixtures", "tests", "tools", "generated"):
        shutil.copytree(REPO_ROOT / rel_dir, dest / rel_dir)
    for rel_file in (
        "README.md",
        "README_EN.md",
        "CONTRIBUTING.md",
        "CHANGELOG.md",
        "RELEASE.md",
        "HANDBOOK_VERSION",
        "LICENSE",
        "pyproject.toml",
    ):
        shutil.copy2(REPO_ROOT / rel_file, dest / rel_file)
    return dest


def test_p2_01_doc_contract_catches_exact_version_mixed_rows_counts_and_license(
    tmp_path: Path,
) -> None:
    """P2-01: Catch all 6 Codex-reproduced bypasses plus exit-code & rule-link drift."""
    clean = _copy_docs_repo(tmp_path / "clean")
    assert verify_docs_contracts(clean) == []

    # 1. Substring version bypass: README_EN.md 3.15.3 -> 3.15.30
    r_31530 = _copy_docs_repo(tmp_path / "ver_31530")
    en1 = r_31530 / "README_EN.md"
    _write_lf(en1, en1.read_text(encoding="utf-8").replace("3.15.3", "3.15.30", 1))
    assert any("verified interpreters" in e for e in verify_docs_contracts(r_31530))

    # 2. Injecting unverified CPython 3.12.10 into verified interpreters row
    r_31210 = _copy_docs_repo(tmp_path / "ver_31210")
    en2 = r_31210 / "README_EN.md"
    _write_lf(
        en2,
        en2.read_text(encoding="utf-8").replace(
            "`CPython 3.11.18`, `CPython 3.12.16`",
            "`CPython 3.11.18`, `CPython 3.12.10`, `CPython 3.12.16`",
            1,
        ),
    )
    assert any("verified interpreters" in e for e in verify_docs_contracts(r_31210))

    # 3. Changing A001 units 6 -> 600 in mixed.jsonl table
    r_600 = _copy_docs_repo(tmp_path / "units_600")
    en3 = r_600 / "README_EN.md"
    _write_lf(
        en3,
        en3.read_text(encoding="utf-8").replace(
            "`A001`, `6` units", "`A001`, `600` units", 1
        ),
    )
    assert any("units 600 != expected 6" in e for e in verify_docs_contracts(r_600))

    # 4. Changing invalid_boxes -> invalid_sku in mixed.jsonl table
    r_err = _copy_docs_repo(tmp_path / "err_sku")
    en4 = r_err / "README_EN.md"
    _write_lf(
        en4,
        en4.read_text(encoding="utf-8").replace("`invalid_boxes`", "`invalid_sku`", 1),
    )
    assert any("invalid_sku" in e for e in verify_docs_contracts(r_err))

    # 5. Substring count bypass: README.md succeeded_count = 2 -> succeeded_count = 20
    r_20 = _copy_docs_repo(tmp_path / "succ_20")
    zh5 = r_20 / "README.md"
    _write_lf(
        zh5,
        zh5.read_text(encoding="utf-8").replace(
            "succeeded_count = 2", "succeeded_count = 20", 1
        ),
    )
    assert any("succeeded_count" in e for e in verify_docs_contracts(r_20))

    # 6. Truncating LICENSE to its first 4 lines
    r_trunc = _copy_docs_repo(tmp_path / "trunc_license")
    lic = r_trunc / "LICENSE"
    first4 = "\n".join(lic.read_text(encoding="utf-8").splitlines()[:4]) + "\n"
    _write_lf(lic, first4)
    errs_trunc = verify_docs_contracts(r_trunc)
    assert any(
        "LICENSE" in e and ("SHA-256" in e or "truncated" in e) for e in errs_trunc
    )

    # 7. Change README_EN.md exit code 2 -> 9
    r_exit = _copy_docs_repo(tmp_path / "bad_exit")
    en7 = r_exit / "README_EN.md"
    _write_lf(
        en7,
        en7.read_text(encoding="utf-8").replace(
            "| `2` | Import completed", "| `9` | Import completed", 1
        ),
    )
    assert any("CLI exit-code table codes" in e for e in verify_docs_contracts(r_exit))

    # 8. Delete LICENSE link & break rule link
    r_link = _copy_docs_repo(tmp_path / "bad_link")
    zh8 = r_link / "README.md"
    _write_lf(
        zh8,
        zh8.read_text(encoding="utf-8")
        .replace("](./LICENSE)", "](https://example.com)")
        .replace(
            "[PY-FUN-001](./handbook/rules/PY-FUN-001.md)",
            "[PY-FUN-999](./handbook/rules/PY-FUN-999.md)",
            1,
        ),
    )
    errs_link = verify_docs_contracts(r_link)
    assert any("./LICENSE" in e for e in errs_link)
    assert any("rule link cell" in e for e in errs_link)


def test_p2_02_doc_contract_rejects_prerelease_verified_versions_and_row_swaps(
    tmp_path: Path,
) -> None:
    """P2-02: Full version identifiers reject rc/b/a suffixes and duplicate/swapped rows."""
    # Clean repo containing historical `3.15.0rc2` note in uv row MUST still pass
    clean = _copy_docs_repo(tmp_path / "clean_with_historical_rc")
    assert "3.15.0rc2" in (clean / "README_EN.md").read_text(encoding="utf-8")
    assert "3.15.0rc2" in (clean / "README.md").read_text(encoding="utf-8")
    assert verify_docs_contracts(clean) == []

    # 1. Pre-release suffixes in README_EN.md verified row: 3.15.3rc1, 3.15.3b1, 3.15.3a1
    for bad_ver in ("3.15.3rc1", "3.15.3b1", "3.15.3a1", "3.15.30"):
        repo = _copy_docs_repo(tmp_path / f"ver_{bad_ver}")
        _replace_once_strict(
            repo / "README_EN.md",
            "`CPython 3.15.3`",
            f"`CPython {bad_ver}`",
        )
        errs = verify_docs_contracts(repo)
        assert any(bad_ver in e for e in errs), f"{bad_ver}: {errs}"

    # 2. Duplicate row label: renaming `Not Verified in Current Matrix` to `Verified Interpreters`
    repo_dup_lbl = _copy_docs_repo(tmp_path / "dup_ver_label")
    _replace_once_strict(
        repo_dup_lbl / "README_EN.md",
        "| Not Verified in Current Matrix |",
        "| Verified Interpreters |",
    )
    errs_dup = verify_docs_contracts(repo_dup_lbl)
    assert any("duplicate row labels" in e for e in errs_dup)
    assert any("row 4 label" in e for e in errs_dup)

    # 3. Swapping verified and unverified row labels in README.md
    repo_swap = _copy_docs_repo(tmp_path / "swap_zh_labels")
    zh = repo_swap / "README.md"
    _replace_once_strict(
        zh,
        "| 当前实测验证解释器 |",
        "| __TEMP_VERIFIED__ |",
    )
    _replace_once_strict(
        zh,
        "| 当前未实际验证范围 |",
        "| 当前实测验证解释器 |",
    )
    _replace_once_strict(
        zh,
        "| __TEMP_VERIFIED__ |",
        "| 当前未实际验证范围 |",
    )
    errs_swap = verify_docs_contracts(repo_swap)
    assert any("row 3 label" in e for e in errs_swap)
    assert any("row 4 label" in e for e in errs_swap)

    # 4. Pre-release suffix inside handbook/version-policy.md Section 6
    repo_vp = _copy_docs_repo(tmp_path / "vp_rc1")
    _replace_once_strict(
        repo_vp / "handbook" / "version-policy.md",
        "`CPython 3.15.3 (final)`",
        "`CPython 3.15.3rc1 (final)`",
    )
    errs_vp = verify_docs_contracts(repo_vp)
    assert any("version-policy.md" in e and "3.15.3rc1" in e for e in errs_vp)


def _copy_full_repo_for_verify(dest: Path) -> Path:
    for rel_dir in (
        "handbook",
        "examples",
        "fixtures",
        "tests",
        "generated",
        "tools",
        "configs",
        "ai",
        "skills",
        "integrations",
        ".github",
    ):
        src = REPO_ROOT / rel_dir
        if src.exists():
            shutil.copytree(src, dest / rel_dir)
    site_readme = REPO_ROOT / "site" / "README.md"
    if site_readme.is_file():
        (dest / "site").mkdir(parents=True, exist_ok=True)
        shutil.copy2(site_readme, dest / "site" / "README.md")
    for rel_file in (
        "AGENTS.md",
        "CONTRIBUTING.md",
        "CHANGELOG.md",
        "RELEASE.md",
        "HANDBOOK_VERSION",
        "LICENSE",
        "README.md",
        "README_EN.md",
        "pyproject.toml",
        "uv.lock",
        ".editorconfig",
        ".gitattributes",
        ".gitignore",
    ):
        shutil.copy2(REPO_ROOT / rel_file, dest / rel_file)
    return dest


def test_r4_a_preflight_blocks_pytest_when_mypy_junit_xml_configured(
    tmp_path: Path,
) -> None:
    """R4-A: Dangerous [tool.mypy].junit_xml blocks pytest & all tool steps pre-flight."""
    for target_rel in ("uv.lock", "generated/rules.en.md"):
        tag = target_rel.replace("/", "_").replace(".", "_")
        repo = _copy_full_repo_for_verify(tmp_path / f"mypy_junit_{tag}")
        _replace_once_strict(
            repo / "pyproject.toml",
            "warn_unreachable = true",
            f'warn_unreachable = true\njunit_xml = "{target_rel}"',
        )
        guarded = (
            repo / "uv.lock",
            repo / "generated" / "rules.json",
            repo / "generated" / "rules.en.md",
            repo / "tests" / "test_check_diagnostics.py",
        )
        digests_before = {
            p: hashlib.sha256(p.read_bytes()).hexdigest() for p in guarded
        }

        outcomes = run_all_checks(repo)
        by_name = {o.name: o for o in outcomes}

        assert len(outcomes) == 9
        assert not all(o.passed for o in outcomes)
        assert not by_name["mypy-check"].passed
        assert not by_name["fixture-diagnostics"].passed
        assert not by_name["pytest"].passed
        assert "Blocked before launching pytest" in by_name["pytest"].summary
        assert "[Config][Read-Only]" in by_name["mypy-check"].detail
        assert "[Config][Read-Only]" in by_name["pytest"].detail
        for p, expected_hash in digests_before.items():
            assert hashlib.sha256(p.read_bytes()).hexdigest() == expected_hash


def test_r4_b_env_overrides_rejected_redacted_and_cleaned_up(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R4-B: RUFF_OUTPUT_FILE and tool overrides fail pre-flight with redacted logs."""
    repo = _copy_full_repo_for_verify(tmp_path / "secret_env_token" / "repo")
    lock_path = repo / "uv.lock"
    en_path = repo / "generated" / "rules.en.md"
    lock_before = hashlib.sha256(lock_path.read_bytes()).hexdigest()
    en_before = hashlib.sha256(en_path.read_bytes()).hexdigest()

    for key, val in (
        ("RUFF_OUTPUT_FILE", str(lock_path)),
        ("RUFF_OUTPUT_FILE", str(en_path)),
        ("RUFF_OUTPUT_FORMAT", "github"),
        ("RUFF_CACHE_DIR", str(tmp_path / "secret_env_token" / "rcache")),
        ("MYPY_CACHE_DIR", str(tmp_path / "secret_env_token" / "mcache")),
        ("PYTEST_PLUGINS", "secret_env_token_plugin"),
    ):
        with monkeypatch.context() as mp:
            mp.setenv(key, val)
            outcomes = run_all_checks(repo)
            by_name = {o.name: o for o in outcomes}
            assert not by_name["ruff-check"].passed
            assert not by_name["ruff-format-check"].passed
            assert not by_name["mypy-check"].passed
            assert not by_name["fixture-diagnostics"].passed
            assert not by_name["pytest"].passed
            all_text = "\n".join(f"{o.summary}\n{o.detail}" for o in outcomes)
            assert "[Env][Read-Only]" in all_text
            assert key in all_text
            assert "secret_env_token" not in all_text
            assert hashlib.sha256(lock_path.read_bytes()).hexdigest() == lock_before
            assert hashlib.sha256(en_path.read_bytes()).hexdigest() == en_before

    # PYTEST_ADDOPTS error messages must also redact user paths/values
    addopts_errs = validate_external_pytest_addopts(
        "--junitxml=C:/secret_env_token/uv.lock"
    )
    assert addopts_errs
    assert any("--junitxml=<redacted>" in e for e in addopts_errs)
    assert all("secret_env_token" not in e for e in addopts_errs)

    # After monkeypatch contexts exit, environment is clean and unpolluted
    assert preflight_tool_config_and_env(REPO_ROOT).ok


def test_r4_c_run_audited_pytest_rejects_dangerous_extra_pytest_args(
    tmp_path: Path,
) -> None:
    """R4-C: extra_pytest_args cannot write files, alter paths, filter tests, or bypass audit."""
    repo = _copy_full_repo_for_verify(tmp_path / "extra_args_repo")
    guarded = (
        repo / "uv.lock",
        repo / "generated" / "rules.json",
        repo / "generated" / "rules.en.md",
    )
    digests_before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in guarded}

    dangerous_cases: list[tuple[tuple[str, ...], str]] = [
        (("--junitxml=uv.lock",), "[pytest][Read-Only]"),
        (("--junit-xml", "uv.lock"), "[pytest][Read-Only]"),
        (("--audit-report=uv.lock",), "[pytest][Read-Only]"),
        (("--basetemp=uv.lock",), "[pytest][Read-Only]"),
        (("--log-file=uv.lock",), "[pytest][Read-Only]"),
        (("--cov-report=xml:uv.lock",), "[pytest][Read-Only]"),
        (("-o", "cache_dir=uv.lock"), "unauthorized verification flag"),
        (("-k", "test_only_one"), "unauthorized verification flag"),
        (("-m", "not slow"), "unauthorized verification flag"),
        (("--collect-only",), "unauthorized verification flag"),
        (("-p", "no:tools._pytest_audit_plugin"), "unauthorized verification flag"),
        (("-c", "other.toml"), "unauthorized verification flag"),
        (("--rootdir=..",), "unauthorized verification flag"),
        (("tests/test_rule_py_typ_001.py",), "positional test-selection"),
    ]
    for args, expected_token in dangerous_cases:
        out = run_audited_pytest(repo, extra_pytest_args=args, external_addopts="")
        assert not out.passed, f"Expected rejection for {args}"
        assert expected_token in out.detail, f"args={args} detail={out.detail!r}"
        assert "extra_pytest_args" in out.detail
        for p, expected_hash in digests_before.items():
            assert hashlib.sha256(p.read_bytes()).hexdigest() == expected_hash

    # Benign read-only display flags remain accepted without false positives
    assert validate_pytest_extra_args(("-q", "--tb=short", "-ra")) == []


def test_stage2_p2_redaction_and_gbk_console_safety(tmp_path: Path) -> None:
    """Stage 2 P2: Consistent redaction (bare filenames, short flags, configs) & GBK safety."""
    marker = "FICTIONAL_SECRET_MARKER_987"
    non_gbk_name = f"📦_{marker}_𠀀.xml"

    # 1. Bare filename, relative path, absolute path in RUFF_OUTPUT_FILE all redact completely
    for raw_path in (
        f"{marker}.txt",
        f"sub/{marker}.txt",
        f"C:/dir/{marker}.txt",
        non_gbk_name,
    ):
        redacted = redact_env_value("RUFF_OUTPUT_FILE", raw_path)
        assert redacted == "<redacted-path>"
        assert marker not in redacted
        assert "📦" not in redacted

    # 2. Attached short flags and unrecognized flags in PYTEST_ADDOPTS & extra_pytest_args
    for raw_flag, expected_opt in (
        (f"-k{marker}", "-k<redacted>"),
        (f"-o{marker}=1", "-o<redacted>"),
        (f"-p{marker}", "-p<redacted>"),
        (f"-c{marker}.toml", "-c<redacted>"),
        (f"-m{marker}", "-m<redacted>"),
        (f"--junitxml={non_gbk_name}", "--junitxml=<redacted>"),
        (f"--unknown-{marker}", "<unrecognized-flag>"),
    ):
        env_errs = validate_external_pytest_addopts(raw_flag)
        arg_errs = validate_pytest_extra_args((raw_flag,))
        assert env_errs and arg_errs
        for err_list in (env_errs, arg_errs):
            joined = "\n".join(err_list)
            assert expected_opt in joined, f"{raw_flag} -> {joined}"
            assert marker not in joined, f"Marker leaked in {joined!r}"
            assert "📦" not in joined, f"Non-GBK leaked in {joined!r}"

    # 3. sanitize_console_text escapes non-GBK losslessly (never drops via errors="ignore")
    gbk_safe = sanitize_console_text(f"err: 📦 𠀀 {marker}", "gbk")
    gbk_safe.encode("gbk")  # must not raise UnicodeEncodeError
    assert "\\U0001f4e6" in gbk_safe
    assert "\\U00020000" in gbk_safe
    assert marker in gbk_safe

    # 4. Real subprocess tools.verify under default console encoding (no PYTHONUTF8)
    #    with non-GBK secret markers in env AND Ruff/mypy/pytest file-output configs
    repo = _copy_full_repo_for_verify(tmp_path / "gbk_redaction_repo")
    lock_path = repo / "uv.lock"
    en_path = repo / "generated" / "rules.en.md"
    lock_before = hashlib.sha256(lock_path.read_bytes()).hexdigest()
    en_before = hashlib.sha256(en_path.read_bytes()).hexdigest()

    # Case A: RUFF_OUTPUT_FILE set to bare non-GBK filename under default encoding
    sub_env = build_utf8_python_env(
        extra_env={"RUFF_OUTPUT_FILE": non_gbk_name},
    )
    sub_env.pop("PYTHONUTF8", None)
    sub_env.pop("PYTHONIOENCODING", None)
    res_env = run_utf8_subprocess(
        [sys.executable, "-m", "tools.verify", "--root", str(repo)],
        repo,
        env=sub_env,
        enforce_python_utf8=False,
        preserve_tool_env=True,
    )
    assert res_env.returncode == 1
    combined_env = f"{res_env.stdout}\n{res_env.stderr}"
    assert "UnicodeEncodeError" not in combined_env
    assert "Traceback" not in combined_env
    assert "Verification FAILED" in combined_env
    assert "RUFF_OUTPUT_FILE=<redacted-path>" in combined_env
    assert marker not in combined_env
    assert "📦" not in combined_env
    assert hashlib.sha256(lock_path.read_bytes()).hexdigest() == lock_before
    assert hashlib.sha256(en_path.read_bytes()).hexdigest() == en_before

    # Case B: Non-GBK file-output values inside Ruff, mypy, and pytest pyproject.toml
    _replace_once_strict(
        repo / "pyproject.toml",
        "line-length = 88",
        f'line-length = 88\noutput-file = "{non_gbk_name}"',
    )
    _replace_once_strict(
        repo / "pyproject.toml",
        "warn_unreachable = true",
        f'warn_unreachable = true\njunit_xml = "{non_gbk_name}"',
    )
    _replace_once_strict(
        repo / "pyproject.toml",
        'addopts = ["-ra", "--strict-markers", "--strict-config"]',
        f'addopts = ["-ra", "--junitxml={non_gbk_name}"]\nlog_file = "{non_gbk_name}"',
    )
    clean_default_env = build_utf8_python_env()
    clean_default_env.pop("PYTHONUTF8", None)
    clean_default_env.pop("PYTHONIOENCODING", None)
    res_cfg = run_utf8_subprocess(
        [sys.executable, "-m", "tools.verify", "--root", str(repo)],
        repo,
        env=clean_default_env,
        enforce_python_utf8=False,
        preserve_tool_env=True,
    )
    assert res_cfg.returncode == 1
    combined_cfg = f"{res_cfg.stdout}\n{res_cfg.stderr}"
    assert "UnicodeEncodeError" not in combined_cfg
    assert "Traceback" not in combined_cfg
    assert "Verification FAILED" in combined_cfg
    assert "[tool.ruff].output-file" in combined_cfg
    assert "[tool.mypy].junit_xml" in combined_cfg
    assert "[tool.pytest.ini_options].log_file" in combined_cfg
    assert "--junitxml=<redacted>" in combined_cfg
    assert marker not in combined_cfg
    assert "📦" not in combined_cfg
    assert hashlib.sha256(lock_path.read_bytes()).hexdigest() == lock_before
    assert hashlib.sha256(en_path.read_bytes()).hexdigest() == en_before


def test_stage2_handbook_24_chapters_and_dynamic_rules_index(tmp_path: Path) -> None:
    """Verify 24-chapter presence, H1 titles, and dynamic rule index checks."""
    repo_miss = _copy_docs_repo(tmp_path / "missing_ch")
    (repo_miss / "handbook" / "chapters" / "24-ai-coding-agents.md").unlink()
    errs_miss = verify_docs_contracts(repo_miss)
    assert any("Missing handbook chapter file(s)" in e for e in errs_miss)

    repo_bad_h1 = _copy_docs_repo(tmp_path / "bad_ch_h1")
    ch1 = repo_bad_h1 / "handbook" / "chapters" / "01-naming-and-formatting.md"
    _replace_once_strict(ch1, "# 第1章 命名、布局与格式", "# 第1章 错误标题")
    errs_h1 = verify_docs_contracts(repo_bad_h1)
    assert any("01-naming-and-formatting.md H1 heading" in e for e in errs_h1)

    repo_bad_ch_rule = _copy_docs_repo(tmp_path / "bad_ch_rule")
    _replace_once_strict(
        repo_bad_ch_rule / "handbook" / "README.md",
        "| [PY-DBT-001](./rules/PY-DBT-001.md)、[PY-DBT-002](./rules/PY-DBT-002.md)、[PY-DBT-003](./rules/PY-DBT-003.md)、[PY-DBT-004](./rules/PY-DBT-004.md)、[PY-DBT-005](./rules/PY-DBT-005.md) |",
        "| [PY-DBT-999](./rules/PY-DBT-999.md) |",
    )
    errs_ch_rule = verify_docs_contracts(repo_bad_ch_rule)
    assert any("chapter 16 linked rules cell" in e for e in errs_ch_rule)

    repo_bad_nav = _copy_docs_repo(tmp_path / "bad_nav_rule")
    hb_readme = repo_bad_nav / "handbook" / "README.md"
    _replace_once_strict(
        hb_readme,
        "| [PY-DBT-001](./rules/PY-DBT-001.md) | 【强制】 |",
        "| [PY-DBT-999](./rules/PY-DBT-999.md) | 【强制】 |",
    )
    errs_nav = verify_docs_contracts(repo_bad_nav)
    assert any("handbook/README.md rule cell" in e for e in errs_nav)
