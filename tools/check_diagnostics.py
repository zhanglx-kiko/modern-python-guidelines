"""SSOT-driven diagnostic, tool-config, and file-coverage verifier for Ruff and mypy.

Business-rule diagnostic expectations are loaded exclusively from
``handbook/rules/*.md`` via ``tools._rules.load_all_rules``. Pure configuration
probes (such as ``CONFIG-MYPY-STRICT``) are explicitly separated from handbook
business rules.

Key guarantees:
- P1-01: Every Ruff invocation passes ``--no-cache --no-fix --no-fix-only`` and
  ``pyproject.toml`` forbids ``fix`` / ``fix-only`` / ``unsafe-fixes``, so read-only
  verification never mutates source or fixture files.
- P1-03: Strict repository config validation, non-empty stderr rejection (including
  mypy invalid boolean/option errors on exit 0), and explicit scanned-file coverage
  proof via ``ruff check --show-files`` and ``mypy -v`` ``BuildSource`` logs.
- P1-04: Exact AST span matching (1-based Unicode character columns for Ruff 0.17.7;
  0-based UTF-8 byte columns for mypy 2.4.1 ``--no-native-parser``) so nested or
  same-line sibling calls cannot masquerade as the target call's diagnostic.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
import tempfile
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from tools._common import (
    MYPY_ENV_OVERRIDE_KEYS,
    REPO_ROOT,
    RUFF_ENV_OVERRIDE_KEYS,
    DiagnosticSpan,
    find_bare_except_spans,
    find_call_argument_spans_in_function,
    find_fixture_spans,
    find_function_def_spans,
    find_mutable_default_spans,
    find_none_comparison_spans,
    iter_project_files,
    iter_python_files,
    normalize_rel_posix,
    read_utf8_text,
    run_utf8_subprocess,
    safe_write_line,
    sanitize_config_key,
    validate_forbidden_tool_env,
)
from tools._rules import (
    DIAGNOSTIC_LOCATION_BY_CODE,
    SUPPORTED_DIAGNOSTIC_TOOLS,
    RuleSpec,
    RuleValidationError,
    load_all_rules,
)

REQUIRED_RUFF_SELECT_CODES: frozenset[str] = frozenset(
    {"E4", "E7", "E9", "F", "I", "B006", "B023", "B904", "DTZ005"}
)
# Representative effective Ruff rule codes for each required selector and mapped rule.
REQUIRED_RUFF_EFFECTIVE_CODES: tuple[str, ...] = (
    "E402",
    "E711",
    "E722",
    "F401",
    "I001",
    "B006",
    "B023",
    "B904",
    "DTZ005",
    "F403",
)

# Controlled allowlists for this verification repository's pyproject.toml.
# Note: These allowlists reflect this repository's read-only verification gate
# policy rather than claiming other Ruff/mypy options are invalid generally.
ALLOWED_RUFF_TOP_KEYS: frozenset[str] = frozenset(
    {"target-version", "line-length", "lint", "format"}
)
ALLOWED_RUFF_LINT_KEYS: frozenset[str] = frozenset({"select"})
ALLOWED_RUFF_FORMAT_KEYS: frozenset[str] = frozenset(
    {"quote-style", "indent-style", "line-ending"}
)
RUFF_WRITABLE_KEYS: frozenset[str] = frozenset(
    {"fix", "fix-only", "unsafe-fixes", "output-file", "cache-dir"}
)
RUFF_ENV_STRIP_KEYS: tuple[str, ...] = RUFF_ENV_OVERRIDE_KEYS

# Exact 13 flags enabled by `--strict` in locked mypy 2.4.1 (verified against
# mypy 2.4.1 `mypy/main.py` and `mypy --help`). Distinct from mypy default-on
# safety flags (`strict_optional`, `no_implicit_optional`, `warn_no_return`,
# `strict_bytes`) and project-explicit flags (`python_version`,
# `show_error_codes`, `warn_unreachable`).
MYPY_2_4_1_STRICT_FLAGS: tuple[str, ...] = (
    "disallow_any_generics",
    "disallow_subclassing_any",
    "disallow_untyped_calls",
    "disallow_untyped_defs",
    "disallow_incomplete_defs",
    "check_untyped_defs",
    "disallow_untyped_decorators",
    "warn_redundant_casts",
    "warn_unused_ignores",
    "warn_return_any",
    "no_implicit_reexport",
    "strict_equality",
    "extra_checks",
)
MYPY_2_4_1_DEFAULT_ON_SAFETY_FLAGS: tuple[str, ...] = (
    "strict_optional",
    "no_implicit_optional",
    "warn_no_return",
    "strict_bytes",
)
ALLOWED_MYPY_KEYS: frozenset[str] = frozenset(
    {"python_version", "strict", "show_error_codes", "warn_unreachable"}
)
MYPY_WRITABLE_OR_SIDE_EFFECT_KEYS: frozenset[str] = frozenset(
    {
        "junit_xml",
        "junit_format",
        "install_types",
        "non_interactive",
        "cache_dir",
        "timing_stats",
        "line_checking_stats",
        "quickstart_file",
        "mypyc_annotation_file",
        "plugins",
    }
)
MYPY_ENV_STRIP_KEYS: tuple[str, ...] = MYPY_ENV_OVERRIDE_KEYS

_BUILD_SOURCE_PATH_RE = re.compile(
    r"^LOG:\s+Found source:\s+BuildSource\(path=(?P<path_repr>'(?:\\.|[^'])*'|\"(?:\\.|[^\"])*\"),"
)


class DiagnosticCheckError(ValueError):
    """Raised when a tool report cannot be parsed or fails contract validation."""


@dataclass(frozen=True, slots=True)
class RuffFinding:
    file: str
    code: str
    line: int
    column: int
    message: str
    end_line: int | None = None
    end_column: int | None = None


@dataclass(frozen=True, slots=True)
class MypyFinding:
    file: str
    severity: str
    code: str | None
    line: int
    column: int
    message: str
    end_line: int | None = None
    end_column: int | None = None


@dataclass(frozen=True, slots=True)
class ExpectedDiagnostic:
    owner_id: str
    kind: str  # "handbook-rule" | "config-probe"
    tool: str
    rel_path: str
    code: str
    location: str
    expected_spans: tuple[DiagnosticSpan, ...]
    symbol: str
    expected_count: int = 1


@dataclass(frozen=True, slots=True)
class DiagnosticSuiteResult:
    errors: tuple[str, ...]
    ruff_settings_summary: tuple[str, ...]
    ruff_findings: tuple[RuffFinding, ...]
    mypy_errors: tuple[MypyFinding, ...]
    mypy_notes: tuple[MypyFinding, ...]
    handbook_expectations: tuple[ExpectedDiagnostic, ...]
    config_probes: tuple[ExpectedDiagnostic, ...]
    ruff_scanned_files: tuple[str, ...] = ()
    mypy_scanned_files: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0


def classify_mypy_stderr(raw_stderr: str, *, verbose: bool = False) -> list[str]:
    """Flag any unexpected mypy stderr line (including config errors on exit 0).

    When ``verbose=True`` (``mypy -v``), standard mypy progress lines begin with
    ``LOG:``. Any non-empty line without the ``LOG:`` prefix is treated as an
    unexpected configuration or runtime error rather than relying on a fragile
    allowlist of English error strings.
    """
    issues: list[str] = []
    for raw_line in raw_stderr.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if verbose and line.startswith("LOG:"):
            continue
        issues.append(f"[mypy stderr] Configuration or runtime error: {line}")
    return issues


def classify_ruff_stderr(raw_stderr: str) -> list[str]:
    """Flag any non-empty Ruff stderr line as a configuration or runtime error."""
    issues: list[str] = []
    for raw_line in raw_stderr.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        issues.append(f"[Ruff stderr] Configuration or runtime error: {line}")
    return issues


def _load_pyproject_tool_table(
    config_path: Path,
) -> tuple[dict[str, object] | None, list[str]]:
    if not config_path.is_file():
        return None, [f"[Config] Configuration file not found: {config_path}"]
    try:
        data = tomllib.loads(read_utf8_text(config_path))
    except (tomllib.TOMLDecodeError, ValueError, OSError) as exc:
        return None, [f"[Config] Failed to parse {config_path}: {exc}"]
    tool = data.get("tool")
    if not isinstance(tool, dict):
        return None, ["[Config] pyproject.toml missing [tool] table"]
    return tool, []


def find_unauthorized_ruff_configs(repo_root: Path) -> list[str]:
    """Reject stray/subdirectory Ruff config files that could override root settings.

    Checks all non-ignored project files for ``ruff.toml``, ``.ruff.toml``, or any
    non-root ``pyproject.toml`` defining ``[tool.ruff]`` (or invalid TOML).
    """
    errors: list[str] = []
    for file_path in iter_project_files(repo_root):
        rel = file_path.relative_to(repo_root).as_posix()
        name = file_path.name
        if name in {"ruff.toml", ".ruff.toml"}:
            errors.append(
                f"[Config] Unauthorized Ruff configuration file found: {rel} "
                "(all Ruff settings in this repository must live exclusively "
                "in root pyproject.toml)"
            )
        elif name == "pyproject.toml" and rel != "pyproject.toml":
            try:
                nested = tomllib.loads(read_utf8_text(file_path))
            except (tomllib.TOMLDecodeError, ValueError, OSError) as exc:
                errors.append(
                    f"[Config] Unparseable nested pyproject.toml found at {rel}: {exc}"
                )
                continue
            nested_tool = nested.get("tool")
            if isinstance(nested_tool, dict) and "ruff" in nested_tool:
                errors.append(
                    f"[Config] Unauthorized nested [tool.ruff] configuration in {rel} "
                    "(all Ruff settings in this repository must live exclusively "
                    "in root pyproject.toml)"
                )
    return errors


def verify_ruff_config(config_path: Path) -> list[str]:
    """Verify repository-controlled `[tool.ruff]` settings using a strict allowlist.

    Rejects write/output options (`fix`, `fix-only`, `unsafe-fixes`, `output-file`,
    `cache-dir`), exclusion/ignore/extend overrides, and unknown keys BEFORE any
    Ruff subprocess is launched.
    """
    tool, load_errors = _load_pyproject_tool_table(config_path)
    if tool is None:
        return load_errors

    errors: list[str] = []
    ruff = tool.get("ruff")
    if not isinstance(ruff, dict):
        return ["[Config] Missing [tool.ruff] section"]

    for key in ruff:
        if key in ALLOWED_RUFF_TOP_KEYS:
            continue
        safe_key = sanitize_config_key(key)
        if key in RUFF_WRITABLE_KEYS:
            errors.append(
                f"[Config][Read-Only] [tool.ruff].{safe_key} is forbidden to preserve "
                "read-only verification (value redacted)"
            )
        else:
            errors.append(
                f"[Config] [tool.ruff].{safe_key} (value redacted) is outside this "
                "verification repository's controlled allowlist "
                f"({sorted(ALLOWED_RUFF_TOP_KEYS)})"
            )

    if ruff.get("target-version") != "py311":
        errors.append(
            f"[Config] [tool.ruff].target-version must be 'py311', "
            f"got {ascii(ruff.get('target-version'))}"
        )
    if type(ruff.get("line-length")) is not int or ruff.get("line-length") != 88:
        errors.append(
            f"[Config] [tool.ruff].line-length must be 88, "
            f"got {ascii(ruff.get('line-length'))}"
        )

    lint = ruff.get("lint")
    if not isinstance(lint, dict):
        errors.append("[Config] Missing [tool.ruff.lint] section")
    else:
        for key in lint:
            if key not in ALLOWED_RUFF_LINT_KEYS:
                safe_key = sanitize_config_key(key)
                errors.append(
                    f"[Config] [tool.ruff.lint].{safe_key} (value redacted) is outside this "
                    "verification repository's controlled allowlist "
                    f"({sorted(ALLOWED_RUFF_LINT_KEYS)})"
                )
        select = lint.get("select")
        if not isinstance(select, list) or not all(isinstance(x, str) for x in select):
            errors.append(
                "[Config] [tool.ruff.lint].select must be a list of rule codes"
            )
        else:
            missing_select = sorted(REQUIRED_RUFF_SELECT_CODES - set(select))
            if missing_select:
                errors.append(
                    f"[Config] [tool.ruff.lint].select missing required codes: "
                    f"{missing_select}"
                )

    fmt = ruff.get("format")
    if not isinstance(fmt, dict):
        errors.append("[Config] Missing [tool.ruff.format] section")
    else:
        for key in fmt:
            if key not in ALLOWED_RUFF_FORMAT_KEYS:
                safe_key = sanitize_config_key(key)
                errors.append(
                    f"[Config] [tool.ruff.format].{safe_key} (value redacted) is outside this "
                    "verification repository's controlled allowlist "
                    f"({sorted(ALLOWED_RUFF_FORMAT_KEYS)})"
                )
        expected_fmt = {
            "quote-style": "double",
            "indent-style": "space",
            "line-ending": "lf",
        }
        for key, expected_val in expected_fmt.items():
            if fmt.get(key) != expected_val:
                errors.append(
                    f"[Config] [tool.ruff.format].{key} must be {expected_val!r}, "
                    f"got {ascii(fmt.get(key))}"
                )

    return errors


def _is_mypy_writable_or_side_effect_key(key: str) -> bool:
    return key in MYPY_WRITABLE_OR_SIDE_EFFECT_KEYS or key.endswith("_report")


def verify_mypy_config(config_path: Path) -> list[str]:
    """Verify repository-controlled `[tool.mypy]` settings using a strict allowlist.

    Guarantees BEFORE launching mypy that:
    - Required project settings (`python_version = "3.11"`, `strict = true`,
      `show_error_codes = true`, `warn_unreachable = true`) are exact;
    - No file-writing / side-effect options (`junit_xml`, `*_report`,
      `install_types`, `cache_dir`, `timing_stats`, `plugins`, etc.) can execute;
    - No `[[tool.mypy.overrides]]`, inverted boolean weakenings (`allow_any_generics`,
      `no_strict_optional`), default-on weakenings (`strict_optional = false`),
      disabled error codes, or typos (`warn_unreachble`) can bypass checks.

    Note: Disallowing overrides and extra options is this verification repository's
    controlled allowlist policy, not a general limitation of mypy itself.
    """
    tool, load_errors = _load_pyproject_tool_table(config_path)
    if tool is None:
        return load_errors

    mypy_cfg = tool.get("mypy")
    if not isinstance(mypy_cfg, dict):
        return ["[Config] Missing [tool.mypy] section"]

    errors: list[str] = []
    if mypy_cfg.get("python_version") != "3.11":
        errors.append(
            f"[Config] [tool.mypy].python_version must be '3.11', "
            f"got {ascii(mypy_cfg.get('python_version'))}"
        )
    if mypy_cfg.get("strict") is not True:
        errors.append(
            f"[Config] [tool.mypy].strict must be true, got {ascii(mypy_cfg.get('strict'))}"
        )
    if mypy_cfg.get("show_error_codes") is not True:
        errors.append(
            "[Config] [tool.mypy].show_error_codes must be true, "
            f"got {ascii(mypy_cfg.get('show_error_codes'))}"
        )
    if mypy_cfg.get("warn_unreachable") is not True:
        errors.append(
            "[Config] [tool.mypy].warn_unreachable must be true, "
            f"got {ascii(mypy_cfg.get('warn_unreachable'))}"
        )

    for key in mypy_cfg:
        if key in ALLOWED_MYPY_KEYS:
            continue
        safe_key = sanitize_config_key(key)
        if key == "overrides":
            errors.append(
                "[Config] [tool.mypy].overrides is not permitted in this "
                "verification repository's controlled configuration "
                "(prevents local weakening such as allow_any_generics, "
                "strict_optional = false, or disable_error_code)"
            )
        elif _is_mypy_writable_or_side_effect_key(key):
            errors.append(
                f"[Config][Read-Only] [tool.mypy].{safe_key} is forbidden "
                "in read-only verification (value redacted; could write "
                "report/output files, alter cache paths, install packages, "
                "or load plugins)"
            )
        else:
            errors.append(
                f"[Config] [tool.mypy].{safe_key} (value redacted) is outside this "
                "verification repository's controlled allowlist "
                f"({sorted(ALLOWED_MYPY_KEYS)})"
            )

    return errors


def verify_project_tool_config(
    config_path: Path,
    *,
    repo_root: Path | None = None,
) -> list[str]:
    """Verify repository-controlled Ruff and mypy settings plus config hierarchy."""
    errors = [*verify_ruff_config(config_path), *verify_mypy_config(config_path)]
    if repo_root is not None:
        errors.extend(find_unauthorized_ruff_configs(repo_root))
    return errors


def verify_ruff_file_coverage(
    repo_root: Path,
    targets: Sequence[str],
    expected_files: Sequence[str],
    *,
    python_exe: str = sys.executable,
    config_file: Path | None = None,
) -> tuple[list[str], list[str]]:
    """Prove via ``ruff check --no-fix --no-fix-only --config ... --show-files`` coverage.

    Explicitly separates scanned Python files (``.py``) from non-Python configuration
    files (such as ``pyproject.toml``) so file counts always reflect actual Python
    source files scanned.
    """
    effective_config = (
        config_file if config_file is not None else repo_root / "pyproject.toml"
    )
    cmd = [
        python_exe,
        "-m",
        "ruff",
        "check",
        "--no-cache",
        "--no-fix",
        "--no-fix-only",
        "--config",
        str(effective_config),
        "--show-files",
        *targets,
    ]

    res = run_utf8_subprocess(cmd, repo_root, remove_env_keys=RUFF_ENV_STRIP_KEYS)
    errors: list[str] = []
    if res.decode_error:
        errors.append(f"[Ruff coverage] {res.decode_error}")
    errors.extend(classify_ruff_stderr(res.stderr))
    if res.returncode != 0:
        errors.append(
            f"[Ruff coverage] --show-files failed with exit {res.returncode}: "
            f"{res.stderr.strip()}"
        )
        return errors, []

    scanned_python = sorted(
        {
            rel
            for line in res.stdout.splitlines()
            if line.strip()
            and (rel := normalize_rel_posix(Path(line.strip()), repo_root)).endswith(
                ".py"
            )
        }
    )
    scanned_set = set(scanned_python)
    missing = sorted(set(expected_files) - scanned_set)
    if missing:
        errors.append(
            f"[Ruff coverage] Expected Python file(s) not scanned by Ruff "
            f"(excluded or omitted): {missing}"
        )
    return errors, scanned_python


def parse_mypy_verbose_sources(raw_stderr: str, repo_root: Path) -> set[str]:
    """Extract normalized repo-relative paths from mypy ``-v`` ``BuildSource`` logs."""
    scanned: set[str] = set()
    for line in raw_stderr.splitlines():
        match = _BUILD_SOURCE_PATH_RE.match(line.strip())
        if match is None:
            continue
        try:
            raw_path: object = ast.literal_eval(match.group("path_repr"))
        except (SyntaxError, ValueError):
            continue
        if isinstance(raw_path, str) and raw_path:
            scanned.add(normalize_rel_posix(Path(raw_path), repo_root))
    return scanned


def verify_mypy_file_coverage(
    raw_stderr: str,
    repo_root: Path,
    expected_files: Sequence[str],
) -> tuple[list[str], list[str]]:
    """Prove via mypy ``-v`` ``BuildSource`` logs that all expected files were checked."""
    scanned_set = parse_mypy_verbose_sources(raw_stderr, repo_root)
    scanned = sorted(scanned_set)
    errors: list[str] = []
    missing = sorted(set(expected_files) - scanned_set)
    if missing:
        errors.append(
            f"[mypy coverage] Expected Python file(s) not scanned by mypy "
            f"(excluded or omitted): {missing}"
        )
    return errors, scanned


def parse_ruff_json(raw_stdout: str) -> list[RuffFinding]:
    """Parse Ruff ``--output-format json`` stdout into structured findings."""
    stripped = raw_stdout.strip()
    if not stripped:
        raise DiagnosticCheckError("Ruff JSON output is empty")
    try:
        parsed: object = json.loads(stripped)
    except json.JSONDecodeError as exc:
        raise DiagnosticCheckError(f"Invalid Ruff JSON output: {exc}") from exc

    if not isinstance(parsed, list):
        raise DiagnosticCheckError("Ruff JSON output must be a JSON list")

    findings: list[RuffFinding] = []
    for idx, entry in enumerate(parsed):
        if not isinstance(entry, dict):
            raise DiagnosticCheckError(f"Ruff JSON item [{idx}] is not an object")
        filename = entry.get("filename")
        code = entry.get("code")
        message = entry.get("message")
        location = entry.get("location")
        end_location = entry.get("end_location")
        if (
            not isinstance(filename, str)
            or not isinstance(code, str)
            or not isinstance(message, str)
            or not isinstance(location, dict)
        ):
            raise DiagnosticCheckError(
                f"Ruff JSON item [{idx}] is missing required fields"
            )
        row = location.get("row")
        col = location.get("column")
        if type(row) is not int or type(col) is not int:
            raise DiagnosticCheckError(
                f"Ruff JSON item [{idx}] has invalid location row/column"
            )
        end_row: int | None = None
        end_col: int | None = None
        if isinstance(end_location, dict):
            er = end_location.get("row")
            ec = end_location.get("column")
            if type(er) is int and type(ec) is int:
                end_row = er
                end_col = ec
        findings.append(
            RuffFinding(
                file=filename,
                code=code,
                line=row,
                column=col,
                message=message,
                end_line=end_row,
                end_column=end_col,
            )
        )
    return findings


def parse_mypy_jsonl(raw_stdout: str) -> tuple[list[MypyFinding], list[MypyFinding]]:
    """Parse mypy ``--output json`` JSON Lines into ``(errors, notes)``.

    Matches mypy v2.4.1 ``JSONFormatter.report_error``.
    """
    lines = [line for line in raw_stdout.splitlines() if line.strip()]
    errors: list[MypyFinding] = []
    notes: list[MypyFinding] = []

    for idx, line in enumerate(lines, start=1):
        try:
            entry: object = json.loads(line)
        except json.JSONDecodeError as exc:
            raise DiagnosticCheckError(f"Invalid mypy JSON line {idx}: {exc}") from exc
        if not isinstance(entry, dict):
            raise DiagnosticCheckError(f"mypy JSON line {idx} is not an object")

        file_path = entry.get("file")
        line_no = entry.get("line")
        col_no = entry.get("column")
        end_line_raw = entry.get("end_line")
        end_col_raw = entry.get("end_column")
        message = entry.get("message")
        code = entry.get("code")
        severity = entry.get("severity")

        if (
            not isinstance(file_path, str)
            or type(line_no) is not int
            or type(col_no) is not int
            or not isinstance(message, str)
            or (code is not None and not isinstance(code, str))
            or not isinstance(severity, str)
        ):
            raise DiagnosticCheckError(
                f"mypy JSON line {idx} is missing or has invalid required fields"
            )

        end_line: int | None = (
            end_line_raw if type(end_line_raw) is int and end_line_raw >= 0 else None
        )
        end_col: int | None = (
            end_col_raw if type(end_col_raw) is int and end_col_raw >= 0 else None
        )

        finding = MypyFinding(
            file=file_path,
            severity=severity,
            code=code,
            line=line_no,
            column=col_no,
            message=message,
            end_line=end_line,
            end_column=end_col,
        )
        if severity == "error":
            errors.append(finding)
        elif severity == "note":
            notes.append(finding)
        else:
            raise DiagnosticCheckError(
                f"Unexpected mypy diagnostic severity {severity!r} on line {idx}"
            )

    return errors, notes


def evaluate_ruff_settings(
    returncode: int,
    raw_stdout: str,
    raw_stderr: str,
    *,
    required_codes: Sequence[str] = REQUIRED_RUFF_EFFECTIVE_CODES,
) -> tuple[list[str], list[str]]:
    """Verify ``ruff check --no-fix --no-fix-only --show-settings`` confirms settings."""
    errors: list[str] = []
    summary: list[str] = []

    errors.extend(classify_ruff_stderr(raw_stderr))
    if returncode != 0:
        errors.append(
            f"[Ruff settings] --show-settings failed with exit {returncode}: "
            f"{raw_stderr.strip()}"
        )
        return errors, summary

    if not re.search(r"linter\.unresolved_target_version\s*=\s*3\.11\b", raw_stdout):
        errors.append(
            "[Ruff settings] expected linter.unresolved_target_version = 3.11 "
            "in --show-settings output"
        )
    else:
        summary.append("linter.unresolved_target_version=3.11")

    if not re.search(r"linter\.line_length\s*=\s*88\b", raw_stdout):
        errors.append(
            "[Ruff settings] expected linter.line_length = 88 in --show-settings output"
        )
    else:
        summary.append("linter.line_length=88")

    if not re.search(r"(?m)^\s*fix\s*=\s*false\b", raw_stdout):
        errors.append("[Ruff settings] expected fix = false in --show-settings output")
    if not re.search(r"(?m)^\s*fix_only\s*=\s*false\b", raw_stdout):
        errors.append(
            "[Ruff settings] expected fix_only = false in --show-settings output"
        )

    enabled_match = re.search(
        r"linter\.rules\.enabled\s*=\s*\[(?P<rules>.*?)\]",
        raw_stdout,
        re.DOTALL,
    )
    if enabled_match is None:
        errors.append(
            "[Ruff settings] missing linter.rules.enabled block in "
            "--show-settings output"
        )
    else:
        enabled_text = enabled_match.group("rules")
        for req_code in required_codes:
            if not re.search(rf"\({re.escape(req_code)}\)", enabled_text):
                errors.append(
                    f"[Ruff settings] expected rule ({req_code}) in linter.rules.enabled"
                )
        if not errors:
            summary.append(f"enabled={','.join(required_codes)}")

    ignored_match = re.search(
        r"linter\.rules\.ignored\s*=\s*\[(?P<ignored>.*?)\]",
        raw_stdout,
        re.DOTALL,
    )
    if ignored_match is not None:
        ignored_text = ignored_match.group("ignored")
        for req_code in required_codes:
            if re.search(rf"\({re.escape(req_code)}\)", ignored_text):
                errors.append(
                    f"[Ruff settings] required rule ({req_code}) is neutralized in "
                    "linter.rules.ignored"
                )

    return errors, summary


def _ruff_finding_matches_span(act: RuffFinding, span: DiagnosticSpan) -> bool:
    """Match Ruff 1-based Unicode character coordinates against an exact AST span."""
    if act.line != span.start_line or act.column != span.ruff_start_col:
        return False
    return act.end_line == span.end_line and act.end_column == span.ruff_end_col


def _mypy_finding_matches_span(act: MypyFinding, span: DiagnosticSpan) -> bool:
    """Match mypy 0-based UTF-8 byte coordinates against an exact AST span."""
    if act.line != span.start_line or act.column != span.start_byte_col:
        return False
    if act.end_line is not None and act.end_column is not None:
        return act.end_line == span.end_line and act.end_column == span.end_byte_col
    return True


def _format_expected_spans(spans: Sequence[DiagnosticSpan], *, tool: str) -> str:
    if tool == "ruff":
        return ", ".join(
            f"{s.start_line}:{s.ruff_start_col}..{s.end_line}:{s.ruff_end_col}"
            for s in spans
        )
    return ", ".join(
        f"{s.start_line}:{s.start_byte_col}..{s.end_line}:{s.end_byte_col}"
        for s in spans
    )


def evaluate_ruff_report(
    returncode: int,
    raw_stdout: str,
    raw_stderr: str,
    expected: Sequence[ExpectedDiagnostic],
    repo_root: Path,
) -> tuple[list[str], list[RuffFinding]]:
    """Validate a Ruff JSON report against exact expected AST spans."""
    errors: list[str] = []
    errors.extend(classify_ruff_stderr(raw_stderr))

    total_expected = sum(item.expected_count for item in expected)
    expected_exit = 1 if total_expected > 0 else 0

    if returncode not in {0, 1}:
        errors.append(
            f"[Ruff] Tool error or crash (exit {returncode}): {raw_stderr.strip()}"
        )
        return errors, []

    if returncode != expected_exit:
        errors.append(
            f"[Ruff] Expected exit code {expected_exit}, got {returncode}"
            + (f" (stderr: {raw_stderr.strip()})" if raw_stderr.strip() else "")
        )

    try:
        findings = parse_ruff_json(raw_stdout)
    except DiagnosticCheckError as exc:
        errors.append(f"[Ruff] {exc}")
        return errors, []

    normalized = [
        RuffFinding(
            file=normalize_rel_posix(Path(f.file), repo_root),
            code=f.code,
            line=f.line,
            column=f.column,
            message=f.message,
            end_line=f.end_line,
            end_column=f.end_column,
        )
        for f in findings
    ]

    if total_expected == 0:
        if normalized:
            errors.append(
                f"[Ruff] Expected 0 findings, got {len(normalized)}: {normalized}"
            )
        return errors, normalized

    if not normalized:
        errors.append(
            f"[Ruff] Empty diagnostic report; expected {total_expected} finding(s)"
        )
        return errors, normalized

    unmatched = list(normalized)
    for exp in expected:
        if len(set(exp.expected_spans)) != exp.expected_count:
            errors.append(
                f"[Ruff] {exp.owner_id} expected_count={exp.expected_count} "
                "does not match distinct AST spans"
            )
        for span in exp.expected_spans:
            for idx, act in enumerate(unmatched):
                if (
                    act.file == exp.rel_path
                    and act.code == exp.code
                    and _ruff_finding_matches_span(act, span)
                ):
                    unmatched.pop(idx)
                    break
            else:
                span_desc = _format_expected_spans((span,), tool="ruff")
                errors.append(
                    f"[Ruff] Missing expected diagnostic ({exp.kind}:{exp.owner_id}): "
                    f"{exp.rel_path} [{span_desc}] code={exp.code} "
                    f"(location={exp.location}, symbol={exp.symbol}, "
                    f"expected_count={exp.expected_count}); actual={normalized}"
                )

    for extra in unmatched:
        errors.append(
            f"[Ruff] Unexpected extra diagnostic: {extra.file}:{extra.line}:{extra.column} "
            f"code={extra.code} ({extra.message})"
        )

    return errors, normalized


def evaluate_mypy_report(
    returncode: int,
    raw_stdout: str,
    raw_stderr: str,
    expected: Sequence[ExpectedDiagnostic],
    repo_root: Path,
    *,
    verbose_stderr: bool = False,
) -> tuple[list[str], list[MypyFinding], list[MypyFinding]]:
    """Validate a mypy JSON Lines report against exact expected AST spans."""
    errors: list[str] = []
    errors.extend(classify_mypy_stderr(raw_stderr, verbose=verbose_stderr))

    total_expected = sum(item.expected_count for item in expected)
    expected_exit = 1 if total_expected > 0 else 0

    if returncode not in {0, 1}:
        errors.append(
            f"[mypy] Tool error or crash (exit {returncode}): "
            f"{raw_stderr.strip() or raw_stdout.strip()}"
        )
        return errors, [], []

    if returncode != expected_exit:
        non_log = classify_mypy_stderr(raw_stderr, verbose=verbose_stderr)
        suffix = f" (stderr: {'; '.join(non_log)})" if non_log else ""
        errors.append(
            f"[mypy] Expected exit code {expected_exit}, got {returncode}{suffix}"
        )

    try:
        err_findings, note_findings = parse_mypy_jsonl(raw_stdout)
    except DiagnosticCheckError as exc:
        errors.append(f"[mypy] {exc}")
        return errors, [], []

    normalized_errors = [
        MypyFinding(
            file=normalize_rel_posix(Path(f.file), repo_root),
            severity=f.severity,
            code=f.code,
            line=f.line,
            column=f.column,
            message=f.message,
            end_line=f.end_line,
            end_column=f.end_column,
        )
        for f in err_findings
    ]
    normalized_notes = [
        MypyFinding(
            file=normalize_rel_posix(Path(f.file), repo_root),
            severity=f.severity,
            code=f.code,
            line=f.line,
            column=f.column,
            message=f.message,
            end_line=f.end_line,
            end_column=f.end_column,
        )
        for f in note_findings
    ]

    if total_expected == 0:
        if normalized_errors:
            errors.append(
                f"[mypy] Expected 0 error findings, got {len(normalized_errors)}: "
                f"{normalized_errors}"
            )
        return errors, normalized_errors, normalized_notes

    if not normalized_errors:
        errors.append(
            f"[mypy] Empty error report; expected {total_expected} error(s) "
            f"(notes={len(normalized_notes)})"
        )
        return errors, normalized_errors, normalized_notes

    unmatched = list(normalized_errors)
    for exp in expected:
        matched_here = 0
        while matched_here < exp.expected_count:
            match_idx: int | None = None
            for idx, act in enumerate(unmatched):
                if (
                    act.file == exp.rel_path
                    and act.code == exp.code
                    and any(
                        _mypy_finding_matches_span(act, sp) for sp in exp.expected_spans
                    )
                ):
                    match_idx = idx
                    break
            if match_idx is None:
                span_desc = _format_expected_spans(exp.expected_spans, tool="mypy")
                errors.append(
                    f"[mypy] Missing expected diagnostic ({exp.kind}:{exp.owner_id}): "
                    f"{exp.rel_path} [{span_desc}] code={exp.code} "
                    f"(location={exp.location}, symbol={exp.symbol}, "
                    f"expected_count={exp.expected_count}, matched={matched_here}); "
                    f"actual={normalized_errors}"
                )
                break
            unmatched.pop(match_idx)
            matched_here += 1

    for extra in unmatched:
        errors.append(
            f"[mypy] Unexpected extra error diagnostic: "
            f"{extra.file}:{extra.line}:{extra.column} "
            f"code={extra.code} ({extra.message})"
        )

    return errors, normalized_errors, normalized_notes


def _resolve_ast_spans(
    fixture_path: Path,
    symbol: str,
    location: str,
    callee: str | None,
) -> tuple[DiagnosticSpan, ...]:
    if location == "default_value":
        return find_mutable_default_spans(fixture_path, symbol)
    if location == "def_header":
        return find_function_def_spans(fixture_path, symbol)
    if location == "none_comparison":
        return find_none_comparison_spans(fixture_path, symbol)
    if location == "bare_except":
        return find_bare_except_spans(fixture_path, symbol)
    if location == "call":
        if callee is None:
            raise DiagnosticCheckError(
                "diagnostic_location='call' requires diagnostic_callee"
            )
        return find_call_argument_spans_in_function(fixture_path, symbol, callee)
    if location in {"loop_capture", "raise_without_from", "naive_now", "star_import"}:
        return find_fixture_spans(fixture_path, symbol, location)
    raise DiagnosticCheckError(f"Unsupported diagnostic_location: {location!r}")


def build_expectations_from_rules(
    repo_root: Path,
    rules: Sequence[RuleSpec],
    *,
    supported_tools: frozenset[str] = SUPPORTED_DIAGNOSTIC_TOOLS,
) -> tuple[list[ExpectedDiagnostic], list[ExpectedDiagnostic], list[str]]:
    """Derive active business-rule diagnostic expectations strictly from rule SSOT.

    Returns ``(handbook_expectations, config_probes, errors)``.
    """
    handbook_expectations: list[ExpectedDiagnostic] = []
    errors: list[str] = []

    for rule in rules:
        for mapping in rule.tools:
            if mapping.config_status != "configured":
                continue
            if mapping.tool not in supported_tools:
                errors.append(
                    f"[SSOT] Configured mapping for {rule.rule_id} uses unconsumed/"
                    f"unsupported tool {mapping.tool!r}"
                )
                continue
            if (
                mapping.diagnostic_fixture is None
                or mapping.diagnostic_symbol is None
                or mapping.diagnostic_location is None
                or mapping.expected_count is None
            ):
                errors.append(
                    f"[SSOT] Configured mapping for {rule.rule_id} ({mapping.tool}) "
                    "is missing required diagnostic fixture/symbol/location/count"
                )
                continue

            incompatible_code = False
            for code in mapping.codes:
                allowed = DIAGNOSTIC_LOCATION_BY_CODE.get((mapping.tool, code))
                if allowed is not None and mapping.diagnostic_location not in allowed:
                    errors.append(
                        f"[SSOT] {rule.rule_id}: tool {mapping.tool!r} code {code!r} "
                        f"requires diagnostic_location in {sorted(allowed)}, "
                        f"got {mapping.diagnostic_location!r}"
                    )
                    incompatible_code = True
            if incompatible_code:
                continue

            fixture_abs = repo_root / mapping.diagnostic_fixture
            try:
                spans = _resolve_ast_spans(
                    fixture_abs,
                    mapping.diagnostic_symbol,
                    mapping.diagnostic_location,
                    mapping.diagnostic_callee,
                )
            except (KeyError, DiagnosticCheckError, ValueError, OSError) as exc:
                errors.append(
                    f"[SSOT] Failed to resolve diagnostic location for {rule.rule_id}: "
                    f"{exc}"
                )
                continue

            for code in mapping.codes:
                symbol_desc = (
                    f"{mapping.diagnostic_symbol}->{mapping.diagnostic_callee}"
                    if mapping.diagnostic_callee
                    else mapping.diagnostic_symbol
                )
                handbook_expectations.append(
                    ExpectedDiagnostic(
                        owner_id=rule.rule_id,
                        kind="handbook-rule",
                        tool=mapping.tool,
                        rel_path=mapping.diagnostic_fixture,
                        code=code,
                        location=mapping.diagnostic_location,
                        expected_spans=spans,
                        symbol=symbol_desc,
                        expected_count=mapping.expected_count,
                    )
                )

    # Pure configuration probe: distinct from handbook business rules.
    untyped_rel = "fixtures/violations/untyped_function.py"
    untyped_abs = repo_root / untyped_rel
    config_probes: list[ExpectedDiagnostic] = []
    if not untyped_abs.is_file():
        errors.append(f"[ConfigProbe] Missing probe file: {untyped_rel}")
    else:
        probe_spans = find_function_def_spans(untyped_abs, "calculate_units_untyped")
        config_probes.append(
            ExpectedDiagnostic(
                owner_id="CONFIG-MYPY-STRICT",
                kind="config-probe",
                tool="mypy",
                rel_path=untyped_rel,
                code="no-untyped-def",
                location="def_header",
                expected_spans=probe_spans,
                symbol="calculate_units_untyped",
                expected_count=1,
            )
        )

    return handbook_expectations, config_probes, errors


def run_diagnostic_checks(
    repo_root: Path = REPO_ROOT,
    *,
    python_exe: str = sys.executable,
    config_file: Path | None = None,
    supported_tools: frozenset[str] = SUPPORTED_DIAGNOSTIC_TOOLS,
    process_env: Mapping[str, str] | None = None,
) -> DiagnosticSuiteResult:
    """Validate project tool configs, env, file coverage, and full-``fixtures/`` diagnostics.

    Pre-flight safety: If Ruff/mypy configuration, Ruff config hierarchy, or
    external tool environment overrides (``RUFF_OUTPUT_FILE``,
    ``RUFF_OUTPUT_FORMAT``, ``RUFF_CACHE_DIR``, ``MYPY_CACHE_DIR``) violate
    this repository's read-only gate policy, ZERO Ruff or mypy subprocesses are
    launched so formal files can never be overwritten.
    """
    all_errors: list[str] = []
    effective_config = (
        config_file if config_file is not None else repo_root / "pyproject.toml"
    )
    active_env = os.environ if process_env is None else process_env

    # 1. Pre-flight allowlist, hierarchy, and environment checks BEFORE ANY subprocess
    ruff_cfg_errors = [
        *verify_ruff_config(effective_config),
        *find_unauthorized_ruff_configs(repo_root),
        *validate_forbidden_tool_env(
            active_env, RUFF_ENV_OVERRIDE_KEYS, source_label="Ruff"
        ),
    ]
    mypy_cfg_errors = [
        *verify_mypy_config(effective_config),
        *validate_forbidden_tool_env(
            active_env, MYPY_ENV_OVERRIDE_KEYS, source_label="mypy"
        ),
    ]
    all_errors.extend(ruff_cfg_errors)
    all_errors.extend(mypy_cfg_errors)
    if all_errors:
        return DiagnosticSuiteResult(
            errors=tuple(all_errors),
            ruff_settings_summary=(),
            ruff_findings=(),
            mypy_errors=(),
            mypy_notes=(),
            handbook_expectations=(),
            config_probes=(),
        )

    # 2. Load business-rule expectations strictly from handbook/rules/*.md SSOT
    try:
        rules = load_all_rules(repo_root)
    except (RuleValidationError, ValueError, OSError) as exc:
        return DiagnosticSuiteResult(
            errors=tuple([*all_errors, f"[SSOT] {exc}"]),
            ruff_settings_summary=(),
            ruff_findings=(),
            mypy_errors=(),
            mypy_notes=(),
            handbook_expectations=(),
            config_probes=(),
        )

    handbook_expectations, config_probes, mapping_errors = (
        build_expectations_from_rules(repo_root, rules, supported_tools=supported_tools)
    )
    all_errors.extend(mapping_errors)

    all_expectations = [*handbook_expectations, *config_probes]
    ruff_expectations = [e for e in all_expectations if e.tool == "ruff"]
    mypy_expectations = [e for e in all_expectations if e.tool == "mypy"]
    unhandled = [e for e in all_expectations if e.tool not in {"ruff", "mypy"}]
    for item in unhandled:
        all_errors.append(
            f"[SSOT] Configured diagnostic expectation for {item.owner_id} "
            f"(tool={item.tool!r}) was not consumed by any runner"
        )

    expected_fixture_files = iter_python_files(repo_root, ("fixtures",))
    if not expected_fixture_files:
        all_errors.append("[Coverage] No Python files discovered under fixtures/")
    if not any(p.startswith("fixtures/violations/") for p in expected_fixture_files):
        all_errors.append("[Coverage] No fixture files under fixtures/violations/")
    if not any(
        p.startswith("fixtures/counterexamples/") for p in expected_fixture_files
    ):
        all_errors.append("[Coverage] No fixture files under fixtures/counterexamples/")

    settings_summary: list[str] = []
    ruff_scanned: list[str] = []
    ruff_findings: list[RuffFinding] = []

    if not ruff_cfg_errors:
        # 3. Verify Ruff --show-settings on a fixture target (strictly read-only, explicit --config)
        settings_target = (
            ruff_expectations[0].rel_path
            if ruff_expectations
            else "fixtures/violations/mutable_default.py"
        )
        ruff_settings_cmd = [
            python_exe,
            "-m",
            "ruff",
            "check",
            "--no-cache",
            "--no-fix",
            "--no-fix-only",
            "--config",
            str(effective_config),
            settings_target,
            "--show-settings",
        ]
        settings_res = run_utf8_subprocess(
            ruff_settings_cmd, repo_root, remove_env_keys=RUFF_ENV_STRIP_KEYS
        )
        if settings_res.decode_error:
            all_errors.append(f"[Ruff settings] {settings_res.decode_error}")
        settings_errors, settings_summary = evaluate_ruff_settings(
            settings_res.returncode,
            settings_res.stdout,
            settings_res.stderr,
        )
        all_errors.extend(settings_errors)

        # 4. Prove Ruff actually scans every Python file under fixtures/
        ruff_cov_errors, ruff_scanned = verify_ruff_file_coverage(
            repo_root,
            ("fixtures",),
            expected_fixture_files,
            python_exe=python_exe,
            config_file=effective_config,
        )
        all_errors.extend(ruff_cov_errors)

        # 5. Batch-scan the ENTIRE fixtures/ tree with Ruff (strictly read-only, explicit --config)
        ruff_json_cmd = [
            python_exe,
            "-m",
            "ruff",
            "check",
            "--no-cache",
            "--no-fix",
            "--no-fix-only",
            "--config",
            str(effective_config),
            "fixtures",
            "--output-format",
            "json",
        ]
        ruff_res = run_utf8_subprocess(
            ruff_json_cmd, repo_root, remove_env_keys=RUFF_ENV_STRIP_KEYS
        )
        if ruff_res.decode_error:
            all_errors.append(f"[Ruff] {ruff_res.decode_error}")
        ruff_errs, ruff_findings = evaluate_ruff_report(
            ruff_res.returncode,
            ruff_res.stdout,
            ruff_res.stderr,
            ruff_expectations,
            repo_root,
        )
        all_errors.extend(ruff_errs)

    mypy_scanned: list[str] = []
    mypy_findings: list[MypyFinding] = []
    mypy_notes: list[MypyFinding] = []

    if not mypy_cfg_errors:
        # 6. Batch-scan the ENTIRE fixtures/ tree with mypy using isolated cache,
        # --no-native-parser (exact CPython AST UTF-8 byte offsets even on inline CJK),
        # and -v (BuildSource coverage proof + strict non-LOG stderr check).
        with tempfile.TemporaryDirectory(prefix="mypy-fixtures-") as cache_dir:
            mypy_cmd = [
                python_exe,
                "-m",
                "mypy",
                "--config-file",
                str(effective_config),
                "--cache-dir",
                cache_dir,
                "--no-native-parser",
                "-v",
                "--output",
                "json",
                "fixtures",
            ]
            mypy_res = run_utf8_subprocess(
                mypy_cmd, repo_root, remove_env_keys=MYPY_ENV_STRIP_KEYS
            )
            if mypy_res.decode_error:
                all_errors.append(f"[mypy] {mypy_res.decode_error}")
            mypy_cov_errors, mypy_scanned = verify_mypy_file_coverage(
                mypy_res.stderr, repo_root, expected_fixture_files
            )
            all_errors.extend(mypy_cov_errors)
            mypy_errs, mypy_findings, mypy_notes = evaluate_mypy_report(
                mypy_res.returncode,
                mypy_res.stdout,
                mypy_res.stderr,
                mypy_expectations,
                repo_root,
                verbose_stderr=True,
            )
            all_errors.extend(mypy_errs)

    return DiagnosticSuiteResult(
        errors=tuple(all_errors),
        ruff_settings_summary=tuple(settings_summary),
        ruff_findings=tuple(ruff_findings),
        mypy_errors=tuple(mypy_findings),
        mypy_notes=tuple(mypy_notes),
        handbook_expectations=tuple(handbook_expectations),
        config_probes=tuple(config_probes),
        ruff_scanned_files=tuple(ruff_scanned),
        mypy_scanned_files=tuple(mypy_scanned),
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.check_diagnostics",
        description="Verify Ruff/mypy configs, scan coverage, and fixtures diagnostics.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=REPO_ROOT,
        help="Repository root directory.",
    )
    args = parser.parse_args(argv)

    result = run_diagnostic_checks(args.root.resolve())
    if not result.ok:
        for err in result.errors:
            safe_write_line(f"ERROR: {err}", stream=sys.stderr)
        return 1

    safe_write_line(
        "OK: Ruff settings & pyproject.toml verified ("
        + ", ".join(result.ruff_settings_summary)
        + f"); scanned fixtures (Ruff={len(result.ruff_scanned_files)} files, "
        + f"mypy={len(result.mypy_scanned_files)} files) and matched "
        + f"{len(result.handbook_expectations)} handbook-rule expectation(s) + "
        + f"{len(result.config_probes)} config probe(s) "
        + f"(Ruff findings={len(result.ruff_findings)}, "
        + f"mypy errors={len(result.mypy_errors)}, "
        + f"mypy notes={len(result.mypy_notes)}, counterexamples static findings=0)."
    )
    for rf in result.ruff_findings:
        safe_write_line(
            f"  [ruff] {rf.file}:{rf.line}:{rf.column} {rf.code} {rf.message}"
        )
    for mf in result.mypy_errors:
        safe_write_line(
            f"  [mypy:{mf.severity}] {mf.file}:{mf.line}:{mf.column} "
            f"{mf.code} {mf.message}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
