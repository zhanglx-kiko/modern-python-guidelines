"""Unified read-only verification entry point for modern-python-guidelines.

Runs inside the active isolated virtual environment using ``sys.executable``.
Strictly read-only with respect to repository files:
- Every Ruff lint call passes ``--no-cache --no-fix --no-fix-only``.
- Ruff format runs with ``--check --no-cache``.
- mypy uses an isolated temporary ``--cache-dir`` with ``--no-native-parser -v``.
- pytest writes its audit JSON and ``cache_dir`` into an isolated temporary directory.
- Does not auto-rewrite ``generated/`` artifacts, install packages, or modify
  ``uv.lock`` (lockfile verification belongs to outer ``uv lock --check`` and
  ``uv sync --locked`` commands).
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import sysconfig
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from tools._common import (
    MYPY_ENV_OVERRIDE_KEYS,
    REPO_ROOT,
    RUFF_ENV_OVERRIDE_KEYS,
    SubprocessResult,
    build_utf8_python_env,
    check_markdown_links,
    check_text_hygiene,
    iter_python_files,
    run_utf8_subprocess,
    safe_write_line,
    validate_forbidden_tool_env,
)
from tools._docs_check import verify_docs_contracts
from tools._pytest_audit_plugin import (
    discover_expected_tests,
    evaluate_pytest_audit,
    validate_external_pytest_addopts,
    validate_pytest_extra_args,
    verify_pytest_config,
)
from tools._rules import RuleValidationError, TestRef, load_all_rules
from tools.check_diagnostics import (
    MYPY_ENV_STRIP_KEYS,
    RUFF_ENV_STRIP_KEYS,
    classify_mypy_stderr,
    classify_ruff_stderr,
    find_unauthorized_ruff_configs,
    verify_mypy_config,
    verify_mypy_file_coverage,
    verify_ruff_config,
    verify_ruff_file_coverage,
)

NORMAL_PYTHON_DIRS: tuple[str, ...] = ("examples", "tools", "tests")


@dataclass(frozen=True, slots=True)
class StepOutcome:
    name: str
    passed: bool
    summary: str
    detail: str = ""


@dataclass(frozen=True, slots=True)
class PreflightResult:
    """Repository-wide pre-flight read-only config and environment check outcome."""

    ruff_errors: tuple[str, ...]
    mypy_errors: tuple[str, ...]
    pytest_errors: tuple[str, ...]

    @property
    def all_errors(self) -> tuple[str, ...]:
        return (*self.ruff_errors, *self.mypy_errors, *self.pytest_errors)

    @property
    def ok(self) -> bool:
        return not self.all_errors


def preflight_tool_config_and_env(
    repo_root: Path,
    *,
    env: Mapping[str, str] | None = None,
    external_addopts: str | None = None,
    extra_pytest_args: Sequence[str] = (),
) -> PreflightResult:
    """Validate ALL Ruff, mypy, and pytest configs and env overrides BEFORE any subprocess.

    Ensures a dangerous setting for one tool (such as ``[tool.mypy].junit_xml``
    or ``RUFF_OUTPUT_FILE``) blocks EVERY subsequent tool and test subprocess
    (including ``pytest`` and any grandchild Ruff/mypy processes inside tests).
    """
    active_env = os.environ if env is None else env
    config_path = repo_root / "pyproject.toml"

    ruff_errors = tuple(
        [
            *verify_ruff_config(config_path),
            *find_unauthorized_ruff_configs(repo_root),
            *validate_forbidden_tool_env(
                active_env, RUFF_ENV_OVERRIDE_KEYS, source_label="Ruff"
            ),
        ]
    )
    mypy_errors = tuple(
        [
            *verify_mypy_config(config_path),
            *validate_forbidden_tool_env(
                active_env, MYPY_ENV_OVERRIDE_KEYS, source_label="mypy"
            ),
        ]
    )
    raw_addopts = (
        active_env.get("PYTEST_ADDOPTS")
        if external_addopts is None
        else external_addopts
    )
    pytest_errors = tuple(
        [
            *validate_pytest_extra_args(extra_pytest_args),
            *validate_external_pytest_addopts(raw_addopts),
            *validate_forbidden_tool_env(
                active_env, ("PYTEST_PLUGINS",), source_label="pytest"
            ),
            *verify_pytest_config(config_path),
        ]
    )
    return PreflightResult(
        ruff_errors=ruff_errors,
        mypy_errors=mypy_errors,
        pytest_errors=pytest_errors,
    )


def _verify_interpreter(expected_python: str | None) -> StepOutcome:
    vi = sys.version_info
    actual_version = f"{vi.major}.{vi.minor}.{vi.micro}"
    impl = platform.python_implementation()
    free_threaded = sysconfig.get_config_var("Py_GIL_DISABLED") == 1
    if free_threaded:
        actual_version += "t"
    gil_enabled = getattr(sys, "_is_gil_enabled", lambda: True)()
    summary = (
        f"{impl} {actual_version} ({vi.releaselevel}) "
        f"GIL={'on' if gil_enabled else 'off'} @ {sys.executable}"
    )

    if impl != "CPython":
        return StepOutcome(
            name="interpreter-check",
            passed=False,
            summary=summary,
            detail=f"Expected CPython implementation, got {impl!r}",
        )
    if vi.releaselevel != "final":
        return StepOutcome(
            name="interpreter-check",
            passed=False,
            summary=summary,
            detail=(
                f"Pre-release interpreter ({vi.releaselevel}) is not permitted "
                "for final-release verification"
            ),
        )
    if free_threaded and gil_enabled is not False:
        return StepOutcome(
            name="interpreter-check",
            passed=False,
            summary=summary,
            detail="Free-threaded verification requires a disabled GIL",
        )
    if expected_python is not None and actual_version != expected_python:
        return StepOutcome(
            name="interpreter-check",
            passed=False,
            summary=summary,
            detail=f"Expected Python {expected_python}, got {actual_version}",
        )
    return StepOutcome(name="interpreter-check", passed=True, summary=summary)


def _check_hygiene_and_links(repo_root: Path) -> StepOutcome:
    checked_files, hygiene_errors = check_text_hygiene(repo_root)
    md_files = [
        "AGENTS.md",
        "README.md",
        "README_EN.md",
        "CONTRIBUTING.md",
        "CHANGELOG.md",
        "RELEASE.md",
        "handbook/README.md",
        "handbook/conventions.md",
        "handbook/version-policy.md",
        "generated/rules.en.md",
        *(
            p.relative_to(repo_root).as_posix()
            for p in sorted((repo_root / "handbook" / "chapters").glob("*.md"))
        ),
        *(
            p.relative_to(repo_root).as_posix()
            for p in sorted((repo_root / "handbook" / "rules").glob("*.md"))
        ),
    ]
    for extra_root in ("configs", "ai", "skills", "integrations"):
        extra_dir = repo_root / extra_root
        if extra_dir.is_dir():
            for md_path in sorted(extra_dir.rglob("*.md")):
                md_files.append(md_path.relative_to(repo_root).as_posix())
    site_readme = repo_root / "site" / "README.md"
    if site_readme.is_file():
        md_files.append("site/README.md")
    local_links, external_urls, link_errors = check_markdown_links(repo_root, md_files)
    all_errors = hygiene_errors + link_errors
    if all_errors:
        return StepOutcome(
            name="text-hygiene-and-links",
            passed=False,
            summary=f"{len(all_errors)} issue(s) across {checked_files} files",
            detail="\n".join(all_errors),
        )
    return StepOutcome(
        name="text-hygiene-and-links",
        passed=True,
        summary=(
            f"UTF-8 no-BOM / LF verified across {checked_files} files; "
            f"{local_links} local relative links/anchors verified offline "
            f"({external_urls} external URLs scheme-checked only)"
        ),
    )


def _run_cmd_step(
    name: str,
    cmd: Sequence[str],
    repo_root: Path,
    *,
    expected_returncode: int = 0,
    stderr_classifier: Callable[[str], list[str]] | None = None,
) -> tuple[StepOutcome, SubprocessResult]:
    res = run_utf8_subprocess(cmd, repo_root)
    errors: list[str] = []
    if res.decode_error:
        errors.append(res.decode_error)
    if res.returncode != expected_returncode:
        errors.append(f"expected exit={expected_returncode}, got exit={res.returncode}")
    if stderr_classifier is not None:
        errors.extend(stderr_classifier(res.stderr))

    combined = "\n".join(
        part.strip() for part in (res.stdout, res.stderr) if part.strip()
    )
    if errors:
        detail = "\n".join(errors)
        if combined:
            detail = f"{detail}\n{combined}"
        return (
            StepOutcome(
                name=name,
                passed=False,
                summary=errors[0],
                detail=detail,
            ),
            res,
        )

    first_line = combined.splitlines()[0] if combined else f"exit={res.returncode}"
    return (
        StepOutcome(
            name=name,
            passed=True,
            summary=f"exit={res.returncode} ({first_line})",
        ),
        res,
    )


def _run_ruff_check_readonly(repo_root: Path) -> StepOutcome:
    """Run strictly read-only Ruff lint with pre-flight allowlist, env & coverage checks."""
    config_path = repo_root / "pyproject.toml"
    cfg_errors = [
        *verify_ruff_config(config_path),
        *find_unauthorized_ruff_configs(repo_root),
        *validate_forbidden_tool_env(
            os.environ, RUFF_ENV_OVERRIDE_KEYS, source_label="Ruff"
        ),
    ]
    if cfg_errors:
        return StepOutcome(
            name="ruff-check",
            passed=False,
            summary=cfg_errors[0],
            detail="\n".join(cfg_errors),
        )

    lint_dirs = (*NORMAL_PYTHON_DIRS, "integrations")
    expected_files = iter_python_files(repo_root, lint_dirs)
    cov_errors, scanned_files = verify_ruff_file_coverage(
        repo_root,
        lint_dirs,
        expected_files,
        python_exe=sys.executable,
        config_file=config_path,
    )

    res = run_utf8_subprocess(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--no-cache",
            "--no-fix",
            "--no-fix-only",
            "--config",
            str(config_path),
            *lint_dirs,
        ],
        repo_root,
        remove_env_keys=RUFF_ENV_STRIP_KEYS,
    )
    errors: list[str] = [*cov_errors]
    if res.decode_error:
        errors.append(res.decode_error)
    errors.extend(classify_ruff_stderr(res.stderr))
    if res.returncode != 0:
        errors.append(f"expected exit=0, got exit={res.returncode}")

    if errors:
        combined = "\n".join(
            part.strip() for part in (res.stdout, res.stderr) if part.strip()
        )
        detail = "\n".join(errors)
        if combined:
            detail = f"{detail}\n{combined}"
        return StepOutcome(
            name="ruff-check",
            passed=False,
            summary=errors[0],
            detail=detail,
        )

    return StepOutcome(
        name="ruff-check",
        passed=True,
        summary=(
            f"exit=0 (All checks passed; read-only --no-fix --no-fix-only; "
            f"config=pyproject.toml; scanned {len(scanned_files)} Python files)"
        ),
    )


def _run_ruff_format_check(repo_root: Path) -> StepOutcome:
    """Run strictly read-only Ruff format --check using pinned root pyproject.toml."""
    config_path = repo_root / "pyproject.toml"
    cfg_errors = [
        *verify_ruff_config(config_path),
        *find_unauthorized_ruff_configs(repo_root),
        *validate_forbidden_tool_env(
            os.environ, RUFF_ENV_OVERRIDE_KEYS, source_label="Ruff"
        ),
    ]
    if cfg_errors:
        return StepOutcome(
            name="ruff-format-check",
            passed=False,
            summary=cfg_errors[0],
            detail="\n".join(cfg_errors),
        )

    res = run_utf8_subprocess(
        [
            sys.executable,
            "-m",
            "ruff",
            "format",
            "--check",
            "--no-cache",
            "--config",
            str(config_path),
            "examples",
            "tools",
            "tests",
            "fixtures",
            "integrations",
        ],
        repo_root,
        remove_env_keys=RUFF_ENV_STRIP_KEYS,
    )
    errors: list[str] = []
    if res.decode_error:
        errors.append(res.decode_error)
    errors.extend(classify_ruff_stderr(res.stderr))
    if res.returncode != 0:
        errors.append(f"expected exit=0, got exit={res.returncode}")

    combined = "\n".join(
        part.strip() for part in (res.stdout, res.stderr) if part.strip()
    )
    if errors:
        detail = "\n".join(errors)
        if combined:
            detail = f"{detail}\n{combined}"
        return StepOutcome(
            name="ruff-format-check",
            passed=False,
            summary=errors[0],
            detail=detail,
        )
    first_line = combined.splitlines()[0] if combined else "exit=0"
    return StepOutcome(
        name="ruff-format-check",
        passed=True,
        summary=f"exit=0 ({first_line}; config=pyproject.toml)",
    )


def _run_mypy_isolated(repo_root: Path) -> StepOutcome:
    """Run strict mypy in an isolated cache AFTER pre-flight allowlist & env checks."""
    config_path = repo_root / "pyproject.toml"
    cfg_errors = [
        *verify_mypy_config(config_path),
        *validate_forbidden_tool_env(
            os.environ, MYPY_ENV_OVERRIDE_KEYS, source_label="mypy"
        ),
    ]
    if cfg_errors:
        return StepOutcome(
            name="mypy-check",
            passed=False,
            summary=cfg_errors[0],
            detail="\n".join(cfg_errors),
        )

    expected_files = iter_python_files(repo_root, NORMAL_PYTHON_DIRS)

    with tempfile.TemporaryDirectory(prefix="mypy-verify-") as cache_dir:
        res = run_utf8_subprocess(
            [
                sys.executable,
                "-m",
                "mypy",
                "--config-file",
                str(config_path),
                "--cache-dir",
                cache_dir,
                "--no-native-parser",
                "-v",
                *NORMAL_PYTHON_DIRS,
            ],
            repo_root,
            remove_env_keys=MYPY_ENV_STRIP_KEYS,
        )

    errors: list[str] = []
    if res.decode_error:
        errors.append(res.decode_error)
    stderr_errors = classify_mypy_stderr(res.stderr, verbose=True)
    errors.extend(stderr_errors)
    cov_errors, scanned_files = verify_mypy_file_coverage(
        res.stderr, repo_root, expected_files
    )
    errors.extend(cov_errors)
    if res.returncode != 0:
        errors.append(f"expected exit=0, got exit={res.returncode}")

    if errors:
        detail_parts = list(errors)
        if res.stdout.strip():
            detail_parts.append(res.stdout.strip())
        return StepOutcome(
            name="mypy-check",
            passed=False,
            summary=errors[0],
            detail="\n".join(detail_parts),
        )

    first_line = res.stdout.strip().splitlines()[0] if res.stdout.strip() else "exit=0"
    return StepOutcome(
        name="mypy-check",
        passed=True,
        summary=f"exit=0 ({first_line}; scanned {len(scanned_files)} files)",
    )


def run_audited_pytest(
    repo_root: Path,
    *,
    python_exe: str = sys.executable,
    extra_pytest_args: Sequence[str] = (),
    external_addopts: str | None = None,
) -> StepOutcome:
    """Execute pytest with full pre-flight read-only guards, AST discovery, and 3-phase audit.

    Validates ``extra_pytest_args``, ``PYTEST_ADDOPTS``, ``PYTEST_PLUGINS``,
    Ruff/mypy env overrides, and all repository tool configs (Ruff, mypy, pytest)
    BEFORE launching pytest so neither pytest nor any grandchild tool subprocess
    launched by tests can overwrite formal files.
    """
    preflight = preflight_tool_config_and_env(
        repo_root,
        external_addopts=external_addopts,
        extra_pytest_args=extra_pytest_args,
    )
    if not preflight.ok:
        if preflight.pytest_errors:
            pf_summary = preflight.pytest_errors[0]
        else:
            pf_summary = (
                "[Pre-Flight] Blocked before launching pytest: "
                f"{preflight.all_errors[0]}"
            )
        return StepOutcome(
            name="pytest",
            passed=False,
            summary=pf_summary,
            detail="\n".join(preflight.all_errors),
        )

    config_path = repo_root / "pyproject.toml"
    raw_addopts = (
        os.environ.get("PYTEST_ADDOPTS")
        if external_addopts is None
        else external_addopts
    )

    required_test_refs: list[TestRef] = []
    try:
        for rule in load_all_rules(repo_root):
            required_test_refs.extend(rule.behavior_tests)
    except (RuleValidationError, ValueError, OSError) as exc:
        return StepOutcome(
            name="pytest",
            passed=False,
            summary="failed to load rule behavior test mappings",
            detail=str(exc),
        )

    try:
        expected_tests = discover_expected_tests(repo_root)
    except (SyntaxError, ValueError, OSError) as exc:
        return StepOutcome(
            name="pytest",
            passed=False,
            summary="failed to discover expected test functions via AST",
            detail=str(exc),
        )

    core_test_files = [
        p
        for p in iter_python_files(repo_root, ("tests",))
        if Path(p).name.startswith("test_")
    ]

    with tempfile.TemporaryDirectory(prefix="pytest-audit-") as tmp_dir:
        tmp_path = Path(tmp_dir)
        report_path = tmp_path / "pytest-audit.json"
        cache_path = tmp_path / "pytest_cache"
        basetemp_path = tmp_path / "basetemp"
        cmd = [
            python_exe,
            "-m",
            "pytest",
            "-c",
            str(config_path),
            "-o",
            f"cache_dir={cache_path}",
            f"--basetemp={basetemp_path}",
            "-p",
            "tools._pytest_audit_plugin",
            f"--audit-report={report_path}",
            *extra_pytest_args,
        ]
        # Strip ALL dangerous tool-override env vars (RUFF_*, MYPY_CACHE_DIR,
        # PYTEST_PLUGINS, PYTEST_ADDOPTS) before spawning pytest, re-attaching
        # ONLY an already-validated safe PYTEST_ADDOPTS value if provided.
        safe_extra_env: dict[str, str] | None = (
            {"PYTEST_ADDOPTS": raw_addopts}
            if raw_addopts is not None and raw_addopts.strip()
            else None
        )
        child_env = build_utf8_python_env(extra_env=safe_extra_env)

        res = run_utf8_subprocess(
            cmd,
            repo_root,
            env=child_env,
            preserve_tool_env=(safe_extra_env is not None),
        )
        errors: list[str] = []
        if res.decode_error:
            errors.append(res.decode_error)

        audit_errors, summary = evaluate_pytest_audit(
            report_path,
            res.returncode,
            expected_tests=expected_tests,
            required_test_refs=required_test_refs,
            core_test_files=core_test_files,
        )
        errors.extend(audit_errors)

        if errors:
            combined = "\n".join(
                part.strip() for part in (res.stdout, res.stderr) if part.strip()
            )
            detail = "\n".join(errors)
            if combined:
                detail = f"{detail}\n{combined}"
            return StepOutcome(
                name="pytest",
                passed=False,
                summary=errors[0],
                detail=detail,
            )

        assert summary is not None
        return StepOutcome(
            name="pytest",
            passed=True,
            summary=(
                f"collected={summary.collected_count}, "
                f"executed={summary.executed_count}, "
                f"passed={summary.passed_count}, "
                f"failed={summary.failed_count}, "
                f"skipped={summary.skipped_count} "
                f"(teardown={summary.teardown_skipped_count}), "
                f"xfailed={summary.xfailed_count}, "
                f"deselected={summary.deselected_count}, "
                f"ast_expected_fns={len(expected_tests)}"
            ),
        )


def _check_replenishment_cli_and_docs(repo_root: Path) -> StepOutcome:
    cmd = [
        sys.executable,
        "-m",
        "examples.replenishment",
        "examples/data/mixed.jsonl",
    ]
    res = run_utf8_subprocess(cmd, repo_root)
    errors: list[str] = []
    cli_payload: dict[str, object] | None = None

    if res.decode_error:
        errors.append(f"CLI UTF-8 decode error: {res.decode_error}")
    if res.returncode != 2:
        errors.append(
            f"CLI mixed.jsonl expected exit 2, got {res.returncode} "
            f"(stderr={res.stderr.strip()!r})"
        )
    else:
        try:
            payload: object = json.loads(res.stdout)
        except json.JSONDecodeError as exc:
            errors.append(f"CLI stdout is not valid JSON: {exc}")
        else:
            if not isinstance(payload, dict):
                errors.append("CLI JSON payload must be an object")
            else:
                cli_payload = payload
                if (
                    payload.get("succeeded_count") != 2
                    or payload.get("failed_count") != 3
                ):
                    errors.append(f"Unexpected counts in CLI output: {payload}")
                records = payload.get("records")
                err_rows = payload.get("errors")
                expected_records = [
                    {"line_number": 1, "sku": "A001", "boxes": 3, "units": 6},
                    {"line_number": 3, "sku": "C003", "boxes": 2, "units": 4},
                ]
                if records != expected_records:
                    errors.append(f"Unexpected records in CLI output: {records!r}")
                if not isinstance(err_rows, list) or len(err_rows) != 3:
                    errors.append(f"Unexpected errors list: {err_rows!r}")
                else:
                    actual_pairs = [
                        (row.get("line_number"), row.get("code"))
                        for row in err_rows
                        if isinstance(row, dict)
                    ]
                    if actual_pairs != [
                        (2, "invalid_boxes"),
                        (4, "invalid_boxes"),
                        (5, "invalid_boxes"),
                    ]:
                        errors.append(
                            f"Unexpected error line/code pairs: {actual_pairs!r}"
                        )

    errors.extend(verify_docs_contracts(repo_root, cli_payload=cli_payload))

    if errors:
        return StepOutcome(
            name="replenishment-cli-and-docs",
            passed=False,
            summary=f"{len(errors)} inconsistency error(s)",
            detail="\n".join(errors),
        )
    return StepOutcome(
        name="replenishment-cli-and-docs",
        passed=True,
        summary=(
            "mixed.jsonl exit=2 (succeeded=2, failed=3); "
            "LICENSE SHA-256, pyproject.toml, README.md, README_EN.md & "
            "version-policy.md exact contracts verified"
        ),
    )


def _preflight_blocked_outcome(
    step_name: str,
    direct_errors: Sequence[str],
    all_errors: Sequence[str],
) -> StepOutcome:
    if direct_errors:
        return StepOutcome(
            name=step_name,
            passed=False,
            summary=direct_errors[0],
            detail="\n".join(direct_errors),
        )
    return StepOutcome(
        name=step_name,
        passed=False,
        summary=(
            f"[Pre-Flight] Blocked before launching {step_name} due to unsafe "
            "repository tool config or environment"
        ),
        detail="\n".join(all_errors),
    )


def run_all_checks(
    repo_root: Path = REPO_ROOT,
    *,
    expected_python: str | None = None,
) -> list[StepOutcome]:
    """Execute the full read-only verification pipeline and return ordered outcomes.

    Performs a unified pure-Python pre-flight check across Ruff, mypy, pytest
    configs and external tool environment variables BEFORE starting ANY tool or
    test subprocess (steps 4–8). If pre-flight fails, NONE of Ruff, mypy,
    fixture-diagnostics, or pytest are launched.
    """
    outcomes: list[StepOutcome] = []

    outcomes.append(_verify_interpreter(expected_python))
    outcomes.append(_check_hygiene_and_links(repo_root))
    outcomes.append(
        _run_cmd_step(
            "generate-check",
            [
                sys.executable,
                "-m",
                "tools.generate",
                "--check",
                "--root",
                str(repo_root),
            ],
            repo_root,
        )[0]
    )

    preflight = preflight_tool_config_and_env(repo_root)
    if not preflight.ok:
        all_pf = preflight.all_errors
        outcomes.append(
            _preflight_blocked_outcome("ruff-check", preflight.ruff_errors, all_pf)
        )
        outcomes.append(
            _preflight_blocked_outcome(
                "ruff-format-check", preflight.ruff_errors, all_pf
            )
        )
        outcomes.append(
            _preflight_blocked_outcome("mypy-check", preflight.mypy_errors, all_pf)
        )
        outcomes.append(
            _preflight_blocked_outcome(
                "fixture-diagnostics",
                (*preflight.ruff_errors, *preflight.mypy_errors),
                all_pf,
            )
        )
        outcomes.append(
            _preflight_blocked_outcome("pytest", preflight.pytest_errors, all_pf)
        )
    else:
        tool_runners: tuple[Callable[[], StepOutcome], ...] = (
            lambda: _run_ruff_check_readonly(repo_root),
            lambda: _run_ruff_format_check(repo_root),
            lambda: _run_mypy_isolated(repo_root),
            lambda: _run_cmd_step(
                "fixture-diagnostics",
                [
                    sys.executable,
                    "-m",
                    "tools.check_diagnostics",
                    "--root",
                    str(repo_root),
                ],
                repo_root,
            )[0],
            lambda: run_audited_pytest(repo_root),
        )
        for runner in tool_runners:
            outcomes.append(runner())

    outcomes.append(_check_replenishment_cli_and_docs(repo_root))
    return outcomes


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.verify",
        description="Run unified read-only verification inside the active venv.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=REPO_ROOT,
        help="Repository root directory.",
    )
    parser.add_argument(
        "--expected-python",
        default=None,
        help="Optional exact CPython version to assert (e.g. 3.11.18 or 3.14.11t).",
    )
    args = parser.parse_args(argv)

    outcomes = run_all_checks(
        args.root.resolve(),
        expected_python=args.expected_python,
    )

    failed = 0
    for outcome in outcomes:
        tag = "PASS" if outcome.passed else "FAIL"
        safe_write_line(f"[{tag}] {outcome.name}: {outcome.summary}")
        if not outcome.passed:
            failed += 1
            if outcome.detail:
                for line in outcome.detail.splitlines():
                    safe_write_line(f"       {line}", stream=sys.stderr)

    safe_write_line(
        "Note: lockfile integrity (`uv lock --check` and `uv sync --locked`) is "
        "verified by the outer uv workflow before running `python -m tools.verify`."
    )
    if failed:
        safe_write_line(
            f"Verification FAILED: {failed}/{len(outcomes)} step(s) failed.",
            stream=sys.stderr,
        )
        return 1

    safe_write_line(f"Verification PASSED: all {len(outcomes)} step(s) succeeded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
