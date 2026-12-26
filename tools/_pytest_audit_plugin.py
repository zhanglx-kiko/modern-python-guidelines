"""Pytest native hook plugin, config guard, and AST discovery auditor (P1-02).

Loaded explicitly by ``tools.verify`` via ``-p tools._pytest_audit_plugin`` with an
isolated ``--audit-report <temp_json>`` path. Tracks all three pytest execution
phases (``setup``, ``call``, ``teardown``), rejects unauthorized discovery-narrowing
options in ``[tool.pytest.ini_options]`` or external ``PYTEST_ADDOPTS``, and
cross-checks cleanly passed node IDs against independent AST discovery of every
``tests/test_*.py`` test function (including literal ``@pytest.mark.parametrize``
case counts) without hardcoding a magic total test count.
"""

from __future__ import annotations

import ast
import json
import re
import shlex
import sys
import sysconfig
import tomllib
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

import pytest

from tools._common import iter_python_files, read_utf8_text, sanitize_config_key
from tools._rules import TestRef

# Controlled allowlists for this verification repository's pytest configuration
# and external PYTEST_ADDOPTS. Only read-only, non-filtering display/strictness
# options are accepted; all file-writing options (--junitxml, --log-file, etc.),
# discovery filters (-k, -m, --collect-only, -o, -c, positional paths), and
# unknown flags are rejected BEFORE pytest starts.
ALLOWED_PYTEST_INI_KEYS: frozenset[str] = frozenset(
    {"testpaths", "pythonpath", "addopts"}
)
PYTEST_WRITABLE_INI_KEYS: frozenset[str] = frozenset(
    {
        "log_file",
        "log_file_mode",
        "log_file_level",
        "log_file_format",
        "log_file_date_format",
        "cache_dir",
        "junit_suite_name",
        "junit_logging",
        "junit_log_passing_tests",
        "junit_duration_report",
        "junit_family",
    }
)
PYTEST_DISCOVERY_INI_KEYS: frozenset[str] = frozenset(
    {
        "python_files",
        "python_functions",
        "python_classes",
        "norecursedirs",
        "collect_ignore",
        "collect_ignore_glob",
    }
)
ALLOWED_PYTEST_NO_VALUE_FLAGS: frozenset[str] = frozenset(
    {
        "-q",
        "--quiet",
        "-v",
        "--verbose",
        "-vv",
        "-vvv",
        "-s",
        "--no-header",
        "--no-summary",
        "--showlocals",
        "-l",
        "--strict-markers",
        "--strict-config",
        "--strict",
        "--full-trace",
    }
)
ALLOWED_PYTEST_VALUE_FLAGS: dict[str, frozenset[str]] = {
    "--tb": frozenset({"auto", "long", "short", "line", "native", "no"}),
    "--color": frozenset({"yes", "no", "auto"}),
    "--capture": frozenset({"fd", "sys", "no", "tee-sys"}),
}
PYTEST_WRITABLE_FLAG_PREFIXES: tuple[str, ...] = (
    "--junitxml",
    "--junit-xml",
    "--junitprefix",
    "--junit-prefix",
    "--log-file",
    "--log-file-mode",
    "--basetemp",
    "--result-log",
    "--pastebin",
    "--cache-clear",
    "--audit-report",
    "--cov",
    "--cov-report",
    "--html",
    "--self-contained-html",
)
TRUSTED_FORBIDDEN_SHORT_VALUE_FLAGS: frozenset[str] = frozenset(
    {"-k", "-m", "-o", "-c", "-p", "-W", "-n", "-b"}
)
TRUSTED_FORBIDDEN_SHORT_FLAGS: frozenset[str] = TRUSTED_FORBIDDEN_SHORT_VALUE_FLAGS | {
    "-x",
    "-v",
    "-q",
}
TRUSTED_FORBIDDEN_LONG_VALUE_FLAGS: frozenset[str] = frozenset(
    {
        "--rootdir",
        "--confcutdir",
        "--override-ini",
        "--deselect",
        "--ignore",
        "--ignore-glob",
        "--maxfail",
    }
)
TRUSTED_FORBIDDEN_LONG_NO_VALUE_FLAGS: frozenset[str] = frozenset(
    {
        "--collect-only",
        "--co",
        "--lf",
        "--last-failed",
        "--ff",
        "--failed-first",
        "--nf",
        "--new-first",
        "--sw",
        "--stepwise",
        "--noconftest",
    }
)
TRUSTED_FORBIDDEN_LONG_FLAGS: frozenset[str] = (
    TRUSTED_FORBIDDEN_LONG_VALUE_FLAGS | TRUSTED_FORBIDDEN_LONG_NO_VALUE_FLAGS
)
_SAFE_SHORT_SUMMARY_FLAG_RE = re.compile(r"^-r[a-zA-Z]+$")
_POSITIVE_INT_RE = re.compile(r"^\d+$")


@dataclass(frozen=True, slots=True)
class ExpectedTestFunction:
    """AST-discovered mandatory test function and its expected minimum case count."""

    __test__: ClassVar[bool] = False

    node_key: str
    min_cases: int = 1


@dataclass(frozen=True, slots=True)
class PytestAuditSummary:
    collectonly: bool
    exitstatus: int
    collected_count: int
    deselected_count: int
    executed_count: int
    passed_count: int
    failed_count: int
    setup_error_count: int
    teardown_error_count: int
    skipped_count: int
    setup_skipped_count: int
    call_skipped_count: int
    teardown_skipped_count: int
    xfailed_count: int
    xpassed_count: int
    initial_collected_nodeids: tuple[str, ...]
    collected_nodeids: tuple[str, ...]
    deselected_nodeids: tuple[str, ...]
    executed_nodeids: tuple[str, ...]
    passed_nodeids: tuple[str, ...]
    teardown_skipped_nodeids: tuple[str, ...]


class _AuditCollector:
    def __init__(self, report_path: Path) -> None:
        self.report_path = report_path
        self.free_threaded = sysconfig.get_config_var("Py_GIL_DISABLED") == 1
        self.initial_collected_nodeids: list[str] = []
        self.collected_nodeids: list[str] = []
        self.deselected_nodeids: list[str] = []
        self.executed_nodeids: list[str] = []
        self.call_passed_nodeids: list[str] = []
        self.call_failed_nodeids: list[str] = []
        self.setup_error_nodeids: list[str] = []
        self.teardown_error_nodeids: list[str] = []
        self.setup_skipped_nodeids: list[str] = []
        self.call_skipped_nodeids: list[str] = []
        self.teardown_skipped_nodeids: list[str] = []
        self.xfailed_nodeids: list[str] = []
        self.xpassed_nodeids: list[str] = []

    @pytest.hookimpl(tryfirst=True)
    def pytest_collection_modifyitems(
        self,
        session: pytest.Session,
        config: pytest.Config,
        items: list[pytest.Item],
    ) -> None:
        del session, config
        self.initial_collected_nodeids = [item.nodeid for item in items]

    def pytest_collection_finish(self, session: pytest.Session) -> None:
        # Runs after ALL pytest_collection_modifyitems hooks (including trylast=True),
        # so collected_nodeids always reflects the actual final item list.
        self.collected_nodeids = [item.nodeid for item in session.items]

    def pytest_deselected(self, items: Sequence[pytest.Item]) -> None:
        self.deselected_nodeids.extend(item.nodeid for item in items)

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        was_xfail = hasattr(report, "wasxfail")
        if report.when == "setup":
            if report.failed:
                self.setup_error_nodeids.append(report.nodeid)
            elif report.skipped:
                if was_xfail:
                    self.xfailed_nodeids.append(report.nodeid)
                else:
                    self.setup_skipped_nodeids.append(report.nodeid)
        elif report.when == "call":
            self.executed_nodeids.append(report.nodeid)
            if report.passed:
                if was_xfail:
                    self.xpassed_nodeids.append(report.nodeid)
                else:
                    self.call_passed_nodeids.append(report.nodeid)
            elif report.failed:
                self.call_failed_nodeids.append(report.nodeid)
            elif report.skipped:
                if was_xfail:
                    self.xfailed_nodeids.append(report.nodeid)
                else:
                    self.call_skipped_nodeids.append(report.nodeid)
        elif report.when == "teardown":
            if report.failed:
                self.teardown_error_nodeids.append(report.nodeid)
            elif report.skipped:
                if was_xfail:
                    self.xfailed_nodeids.append(report.nodeid)
                else:
                    self.teardown_skipped_nodeids.append(report.nodeid)

    def pytest_sessionfinish(
        self,
        session: pytest.Session,
        exitstatus: int | pytest.ExitCode,
    ) -> None:
        # Extension imports during collection or execution may turn the GIL on.
        if self.free_threaded and getattr(sys, "_is_gil_enabled", lambda: True)():
            raise pytest.UsageError("Free-threaded pytest ran with the GIL enabled")
        tainted = (
            set(self.setup_error_nodeids)
            | set(self.setup_skipped_nodeids)
            | set(self.call_failed_nodeids)
            | set(self.call_skipped_nodeids)
            | set(self.teardown_error_nodeids)
            | set(self.teardown_skipped_nodeids)
            | set(self.xfailed_nodeids)
            | set(self.xpassed_nodeids)
        )
        clean_passed_nodeids = [
            nid for nid in self.call_passed_nodeids if nid not in tainted
        ]
        total_skipped = (
            len(self.setup_skipped_nodeids)
            + len(self.call_skipped_nodeids)
            + len(self.teardown_skipped_nodeids)
        )
        payload: dict[str, object] = {
            "collectonly": bool(session.config.option.collectonly),
            "exitstatus": int(exitstatus),
            "collected_count": len(self.collected_nodeids),
            "deselected_count": len(self.deselected_nodeids),
            "executed_count": len(self.executed_nodeids),
            "passed_count": len(clean_passed_nodeids),
            "failed_count": len(self.call_failed_nodeids),
            "setup_error_count": len(self.setup_error_nodeids),
            "teardown_error_count": len(self.teardown_error_nodeids),
            "skipped_count": total_skipped,
            "setup_skipped_count": len(self.setup_skipped_nodeids),
            "call_skipped_count": len(self.call_skipped_nodeids),
            "teardown_skipped_count": len(self.teardown_skipped_nodeids),
            "xfailed_count": len(self.xfailed_nodeids),
            "xpassed_count": len(self.xpassed_nodeids),
            "initial_collected_nodeids": self.initial_collected_nodeids,
            "collected_nodeids": self.collected_nodeids,
            "deselected_nodeids": self.deselected_nodeids,
            "executed_nodeids": self.executed_nodeids,
            "passed_nodeids": clean_passed_nodeids,
            "teardown_skipped_nodeids": self.teardown_skipped_nodeids,
        }
        self.report_path.parent.mkdir(parents=True, exist_ok=True)
        self.report_path.write_text(
            json.dumps(payload, ensure_ascii=True, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--audit-report",
        action="store",
        default=None,
        help="Write structured pytest execution audit JSON to this path.",
    )


def pytest_configure(config: pytest.Config) -> None:
    raw_path = config.getoption("--audit-report")
    if isinstance(raw_path, str) and raw_path.strip():
        config.pluginmanager.register(
            _AuditCollector(Path(raw_path)),
            name="lingxiao_pytest_audit_collector",
        )


def _is_writable_pytest_flag(token: str) -> bool:
    for prefix in PYTEST_WRITABLE_FLAG_PREFIXES:
        if token == prefix or token.startswith(f"{prefix}="):
            return True
    return False


def _redact_flag_token(token: str) -> str:
    """Keep only trusted option names and redact all attached or untrusted values.

    Handles filenames, relative/absolute paths, ``--flag=value``, attached short
    options (e.g., ``-ksecret``, ``-ocache_dir=uv.lock``, ``-pplugin``), and
    arbitrary unrecognized flags consistently without echoing raw values.
    """
    for prefix in PYTEST_WRITABLE_FLAG_PREFIXES:
        if token == prefix:
            return prefix
        if token.startswith(f"{prefix}="):
            return f"{prefix}=<redacted>"

    if token.startswith("--"):
        flag_name, sep, _ = token.partition("=")
        trusted_long = (
            flag_name in ALLOWED_PYTEST_NO_VALUE_FLAGS
            or flag_name in ALLOWED_PYTEST_VALUE_FLAGS
            or flag_name == "--durations"
            or flag_name in TRUSTED_FORBIDDEN_LONG_FLAGS
        )
        if sep:
            return (
                f"{flag_name}=<redacted>"
                if trusted_long
                else "<redacted-flag>=<redacted>"
            )
        return flag_name if trusted_long else "<unrecognized-flag>"

    if token.startswith("-") and len(token) >= 2:
        short_opt = token[:2]
        if len(token) == 2:
            if (
                short_opt in ALLOWED_PYTEST_NO_VALUE_FLAGS
                or short_opt in TRUSTED_FORBIDDEN_SHORT_FLAGS
                or short_opt == "-r"
            ):
                return short_opt
            return "<unrecognized-flag>"
        # Attached short-option payload such as -ksecret, -ocache_dir=uv.lock, -pfoo
        if token[1].isascii() and token[1].isalpha():
            return f"{short_opt}<redacted>"
        return "<unrecognized-flag>"

    return "<redacted>"


def _validate_pytest_flag_tokens(
    tokens: Sequence[str],
    source_label: str,
    *,
    redact_values: bool = True,
) -> list[str]:
    """Enforce a strict read-only, non-filtering allowlist on pytest CLI flags."""
    errors: list[str] = []
    idx = 0
    while idx < len(tokens):
        token = tokens[idx]
        shown = _redact_flag_token(token) if redact_values else token
        if _is_writable_pytest_flag(token):
            errors.append(
                f"[pytest][Read-Only] {source_label} contains file-writing or "
                f"side-effect flag {shown!r} (forbidden before launching pytest)"
            )
            if (
                "=" not in token
                and idx + 1 < len(tokens)
                and not tokens[idx + 1].startswith("-")
            ):
                idx += 2
            else:
                idx += 1
            continue

        if (
            token in ALLOWED_PYTEST_NO_VALUE_FLAGS
            or _SAFE_SHORT_SUMMARY_FLAG_RE.fullmatch(token)
        ):
            idx += 1
            continue

        if token == "-r" and idx + 1 < len(tokens) and tokens[idx + 1].isalpha():
            idx += 2
            continue

        if token == "--durations":
            if idx + 1 < len(tokens) and _POSITIVE_INT_RE.fullmatch(tokens[idx + 1]):
                idx += 2
                continue
            errors.append(f"[pytest] {source_label} has invalid --durations argument")
            idx += (
                2
                if (idx + 1 < len(tokens) and not tokens[idx + 1].startswith("-"))
                else 1
            )
            continue
        if token.startswith("--durations="):
            _, _, val = token.partition("=")
            if _POSITIVE_INT_RE.fullmatch(val):
                idx += 1
                continue
            errors.append(
                f"[pytest] {source_label} has invalid --durations value {shown!r}"
            )
            idx += 1
            continue

        matched_value_flag = False
        for flag_name, allowed_vals in ALLOWED_PYTEST_VALUE_FLAGS.items():
            if token == flag_name:
                if idx + 1 < len(tokens) and tokens[idx + 1] in allowed_vals:
                    idx += 2
                else:
                    errors.append(
                        f"[pytest] {source_label} has disallowed value for {flag_name}"
                    )
                    idx += (
                        2
                        if (
                            idx + 1 < len(tokens)
                            and not tokens[idx + 1].startswith("-")
                        )
                        else 1
                    )
                matched_value_flag = True
                break
            if token.startswith(f"{flag_name}="):
                _, _, val = token.partition("=")
                if val not in allowed_vals:
                    errors.append(
                        f"[pytest] {source_label} has disallowed value {shown!r}"
                    )
                idx += 1
                matched_value_flag = True
                break
        if matched_value_flag:
            continue

        if not token.startswith("-"):
            errors.append(
                f"[pytest] {source_label} contains positional test-selection "
                "argument (redacted) that may restrict the verification suite"
            )
            idx += 1
            continue

        errors.append(
            f"[pytest] {source_label} contains unauthorized verification flag "
            f"{shown!r} (only read-only display/strictness flags are allowed)"
        )
        if (
            (
                token in TRUSTED_FORBIDDEN_SHORT_VALUE_FLAGS
                or token in TRUSTED_FORBIDDEN_LONG_VALUE_FLAGS
            )
            and idx + 1 < len(tokens)
            and not tokens[idx + 1].startswith("-")
        ):
            idx += 2
        else:
            idx += 1
    return errors


def validate_external_pytest_addopts(raw_addopts: str | None) -> list[str]:
    """Reject external PYTEST_ADDOPTS flags outside the read-only verification allowlist.

    Redacts user option values so raw paths or secrets are never echoed into logs.
    """
    if not raw_addopts or not raw_addopts.strip():
        return []
    try:
        tokens = shlex.split(raw_addopts)
    except ValueError:
        return [
            "[pytest] External PYTEST_ADDOPTS has invalid shell quoting "
            "(value redacted)"
        ]
    return _validate_pytest_flag_tokens(
        tokens, "External PYTEST_ADDOPTS", redact_values=True
    )


def validate_pytest_extra_args(extra_args: Sequence[str]) -> list[str]:
    """Validate caller-supplied ``extra_pytest_args`` with the same read-only allowlist.

    Blocks ``--junitxml``, ``--audit-report``, ``--basetemp``, ``-o``, ``-c``,
    ``--rootdir``, ``-p``, ``-k``, ``-m``, ``--collect-only``, ``--log-file``,
    ``--cov-report``, positional paths, and any non-allowlisted flags BEFORE
    pytest starts.
    """
    if not extra_args:
        return []
    return _validate_pytest_flag_tokens(
        list(extra_args), "extra_pytest_args", redact_values=True
    )


def verify_pytest_config(config_path: Path) -> list[str]:
    """Verify repository-controlled `[tool.pytest.ini_options]` via strict allowlist.

    Rejects unauthorized discovery overrides (`python_functions`, `python_files`,
    `python_classes`, `norecursedirs`), file-writing options (`log_file`,
    `cache_dir`, `junit_*`, `addopts` with `--junitxml`/`--log-file`), and unknown
    options BEFORE pytest is started.

    Note: Restricting `[tool.pytest.ini_options]` keys is a verification-gate
    policy of this repository, not a general limitation of pytest itself.
    """
    if not config_path.is_file():
        return [f"[pytest config] Configuration file not found: {config_path}"]
    try:
        data = tomllib.loads(read_utf8_text(config_path))
    except (tomllib.TOMLDecodeError, ValueError, OSError) as exc:
        return [f"[pytest config] Failed to parse {config_path}: {exc}"]

    tool = data.get("tool")
    if not isinstance(tool, dict):
        return ["[pytest config] pyproject.toml missing [tool] table"]
    pytest_table = tool.get("pytest")
    ini_options = (
        pytest_table.get("ini_options") if isinstance(pytest_table, dict) else None
    )
    if not isinstance(ini_options, dict):
        return ["[pytest config] Missing [tool.pytest.ini_options] section"]

    errors: list[str] = []
    if ini_options.get("testpaths") != ["tests"]:
        errors.append(
            "[pytest config] [tool.pytest.ini_options].testpaths must be ['tests'] "
            "(configured value rejected)"
        )
    if ini_options.get("pythonpath") != ["."]:
        errors.append(
            "[pytest config] [tool.pytest.ini_options].pythonpath must be ['.'] "
            "(configured value rejected)"
        )

    addopts = ini_options.get("addopts")
    if addopts is not None:
        tokens: list[str] = []
        if isinstance(addopts, str):
            try:
                tokens = shlex.split(addopts)
            except ValueError:
                errors.append(
                    "[pytest config] Unparseable addopts string (value redacted)"
                )
        elif isinstance(addopts, list) and all(isinstance(x, str) for x in addopts):
            tokens = list(addopts)
        else:
            errors.append(
                "[pytest config] addopts must be a string or list of strings "
                "(value redacted)"
            )
        if tokens:
            errors.extend(
                _validate_pytest_flag_tokens(
                    tokens,
                    "[tool.pytest.ini_options].addopts",
                    redact_values=True,
                )
            )

    for key in ini_options:
        if key in ALLOWED_PYTEST_INI_KEYS:
            continue
        safe_key = sanitize_config_key(key)
        if key in PYTEST_WRITABLE_INI_KEYS:
            errors.append(
                f"[pytest config][Read-Only] [tool.pytest.ini_options].{safe_key} "
                "is forbidden in read-only verification (value redacted)"
            )
        elif key in PYTEST_DISCOVERY_INI_KEYS:
            errors.append(
                f"[pytest config] Unauthorized discovery override "
                f"[tool.pytest.ini_options].{safe_key} (value redacted; "
                "must be omitted in this repository's verification configuration)"
            )
        else:
            errors.append(
                f"[pytest config] [tool.pytest.ini_options].{safe_key} (value redacted) "
                "is outside this repository's controlled allowlist "
                f"({sorted(ALLOWED_PYTEST_INI_KEYS)})"
            )

    return errors


def _extract_parametrize_case_count(
    decorators: Sequence[ast.expr],
) -> int:
    """Compute minimum parametrized cases from literal `@pytest.mark.parametrize` calls."""
    total = 1
    for dec in decorators:
        if not isinstance(dec, ast.Call):
            continue
        func = dec.func
        is_parametrize = (
            isinstance(func, ast.Attribute) and func.attr == "parametrize"
        ) or (isinstance(func, ast.Name) and func.id == "parametrize")
        if not is_parametrize:
            continue

        argvalues: ast.expr | None = None
        if len(dec.args) >= 2:
            argvalues = dec.args[1]
        else:
            for kw in dec.keywords:
                if kw.arg == "argvalues":
                    argvalues = kw.value
                    break
        if isinstance(argvalues, (ast.List, ast.Tuple)):
            total *= max(1, len(argvalues.elts))
    return total


def discover_expected_tests(repo_root: Path) -> list[ExpectedTestFunction]:
    """Independently discover mandatory `test_*` functions under `tests/` via AST.

    Avoids hardcoding a total test count while guaranteeing that custom pytest
    discovery filters (`python_functions`, `python_files`, `conftest` hooks, or
    partial parametrization filters) cannot silently drop tests.
    """
    expected: list[ExpectedTestFunction] = []
    for rel_posix in iter_python_files(repo_root, ("tests",)):
        file_path = repo_root / rel_posix
        if not file_path.name.startswith("test_"):
            continue
        source = read_utf8_text(file_path)
        tree = ast.parse(source, filename=str(file_path))
        for node in tree.body:
            if isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef)
            ) and node.name.startswith("test_"):
                min_cases = _extract_parametrize_case_count(node.decorator_list)
                expected.append(
                    ExpectedTestFunction(
                        node_key=f"{rel_posix}::{node.name}",
                        min_cases=min_cases,
                    )
                )
            elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
                class_cases = _extract_parametrize_case_count(node.decorator_list)
                for item in node.body:
                    if isinstance(
                        item, (ast.FunctionDef, ast.AsyncFunctionDef)
                    ) and item.name.startswith("test_"):
                        fn_cases = _extract_parametrize_case_count(item.decorator_list)
                        expected.append(
                            ExpectedTestFunction(
                                node_key=f"{rel_posix}::{node.name}::{item.name}",
                                min_cases=class_cases * fn_cases,
                            )
                        )
    return expected


def _base_node_key(nodeid: str) -> str:
    """Normalize a pytest nodeid to ``posix_path::[Class::]func`` stripping params."""
    normalized = nodeid.replace("\\", "/")
    path_part, sep, rest = normalized.partition("::")
    if not sep:
        return normalized
    base_rest = rest.split("[", 1)[0]
    return f"{path_part}::{base_rest}"


def _require_int(data: dict[str, object], key: str) -> int:
    val = data.get(key)
    if type(val) is not int or val < 0:
        raise ValueError(f"invalid non-negative integer field {key!r}")
    return val


def _require_str_tuple(data: dict[str, object], key: str) -> tuple[str, ...]:
    val = data.get(key)
    if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
        raise ValueError(f"invalid string list field {key!r}")
    return tuple(val)


def load_pytest_audit_report(report_path: Path) -> PytestAuditSummary:
    """Parse and validate the schema of a generated pytest audit JSON file."""
    if not report_path.is_file():
        raise ValueError(f"pytest audit report file was not created: {report_path}")
    raw = report_path.read_text(encoding="utf-8")
    try:
        parsed: object = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in pytest audit report: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValueError("pytest audit report must be a JSON object")

    collectonly = parsed.get("collectonly")
    if not isinstance(collectonly, bool):
        raise ValueError("invalid bool field 'collectonly'")
    exitstatus = parsed.get("exitstatus")
    if type(exitstatus) is not int:
        raise ValueError("invalid int field 'exitstatus'")

    return PytestAuditSummary(
        collectonly=collectonly,
        exitstatus=exitstatus,
        collected_count=_require_int(parsed, "collected_count"),
        deselected_count=_require_int(parsed, "deselected_count"),
        executed_count=_require_int(parsed, "executed_count"),
        passed_count=_require_int(parsed, "passed_count"),
        failed_count=_require_int(parsed, "failed_count"),
        setup_error_count=_require_int(parsed, "setup_error_count"),
        teardown_error_count=_require_int(parsed, "teardown_error_count"),
        skipped_count=_require_int(parsed, "skipped_count"),
        setup_skipped_count=_require_int(parsed, "setup_skipped_count"),
        call_skipped_count=_require_int(parsed, "call_skipped_count"),
        teardown_skipped_count=_require_int(parsed, "teardown_skipped_count"),
        xfailed_count=_require_int(parsed, "xfailed_count"),
        xpassed_count=_require_int(parsed, "xpassed_count"),
        initial_collected_nodeids=_require_str_tuple(
            parsed, "initial_collected_nodeids"
        ),
        collected_nodeids=_require_str_tuple(parsed, "collected_nodeids"),
        deselected_nodeids=_require_str_tuple(parsed, "deselected_nodeids"),
        executed_nodeids=_require_str_tuple(parsed, "executed_nodeids"),
        passed_nodeids=_require_str_tuple(parsed, "passed_nodeids"),
        teardown_skipped_nodeids=_require_str_tuple(parsed, "teardown_skipped_nodeids"),
    )


def _check_nodeid_list_integrity(
    nodeids: tuple[str, ...],
    expected_count: int,
    field_name: str,
    count_name: str,
) -> list[str]:
    errors: list[str] = []
    if len(nodeids) != expected_count:
        errors.append(
            f"[pytest] Audit internal inconsistency: {field_name} length "
            f"({len(nodeids)}) != {count_name} ({expected_count})"
        )
    invalid = [nid for nid in nodeids if not nid or "::" not in nid]
    if invalid:
        errors.append(
            f"[pytest] Audit internal inconsistency: {field_name} contains invalid "
            f"nodeid(s): {invalid!r}"
        )
    counts = Counter(nodeids)
    duplicates = sorted(f"{nid} (x{cnt})" for nid, cnt in counts.items() if cnt > 1)
    if duplicates:
        errors.append(
            f"[pytest] Duplicate full nodeid(s) detected in {field_name}: {duplicates}"
        )
    return errors


def evaluate_pytest_audit(
    report_path: Path,
    returncode: int,
    *,
    expected_tests: Sequence[ExpectedTestFunction] = (),
    required_test_refs: Sequence[TestRef] = (),
    core_test_files: Sequence[str] = (),
) -> tuple[list[str], PytestAuditSummary | None]:
    """Assert that pytest genuinely executed and cleanly passed all required tests."""
    errors: list[str] = []
    try:
        summary = load_pytest_audit_report(report_path)
    except ValueError as exc:
        errors.append(f"[pytest] Audit report error: {exc} (exit={returncode})")
        return errors, None

    if returncode != 0:
        errors.append(f"[pytest] Non-zero exit code: {returncode}")
    if summary.exitstatus != 0:
        errors.append(f"[pytest] Session exitstatus={summary.exitstatus}")
    if summary.collectonly:
        errors.append("[pytest] --collect-only mode is forbidden for verification")
    if summary.collected_count == 0:
        errors.append("[pytest] Zero tests collected")
    if summary.deselected_count > 0:
        errors.append(
            f"[pytest] {summary.deselected_count} test(s) deselected/filtered out"
        )
    if summary.executed_count == 0:
        errors.append("[pytest] Zero tests executed")
    if summary.executed_count != summary.collected_count:
        errors.append(
            f"[pytest] Executed ({summary.executed_count}) != collected "
            f"({summary.collected_count})"
        )
    if summary.failed_count > 0:
        errors.append(f"[pytest] {summary.failed_count} test(s) failed")
    if summary.setup_error_count > 0:
        errors.append(f"[pytest] {summary.setup_error_count} setup error(s)")
    if summary.teardown_error_count > 0:
        errors.append(f"[pytest] {summary.teardown_error_count} teardown error(s)")
    if summary.teardown_skipped_count > 0:
        errors.append(
            f"[pytest] {summary.teardown_skipped_count} teardown skip(s) detected: "
            f"{list(summary.teardown_skipped_nodeids)}"
        )
    phase_skipped_sum = (
        summary.setup_skipped_count
        + summary.call_skipped_count
        + summary.teardown_skipped_count
    )
    if summary.skipped_count != phase_skipped_sum:
        errors.append(
            f"[pytest] Audit internal inconsistency: skipped_count "
            f"({summary.skipped_count}) != setup+call+teardown skips ({phase_skipped_sum})"
        )
    if summary.skipped_count > 0:
        errors.append(
            f"[pytest] {summary.skipped_count} test(s) skipped "
            f"(setup={summary.setup_skipped_count}, "
            f"call={summary.call_skipped_count}, "
            f"teardown={summary.teardown_skipped_count}; unjustified skips forbidden)"
        )
    if summary.xfailed_count > 0:
        errors.append(
            f"[pytest] {summary.xfailed_count} test(s) xfailed (unjustified xfail forbidden)"
        )
    if summary.xpassed_count > 0:
        errors.append(f"[pytest] {summary.xpassed_count} test(s) xpassed")
    if summary.passed_count != summary.executed_count:
        errors.append(
            f"[pytest] Cleanly passed ({summary.passed_count}) != executed "
            f"({summary.executed_count})"
        )

    # Full-nodeid list length, format, and multiplicity integrity checks (P1-02)
    errors.extend(
        _check_nodeid_list_integrity(
            summary.collected_nodeids,
            summary.collected_count,
            "collected_nodeids",
            "collected_count",
        )
    )
    errors.extend(
        _check_nodeid_list_integrity(
            summary.executed_nodeids,
            summary.executed_count,
            "executed_nodeids",
            "executed_count",
        )
    )
    errors.extend(
        _check_nodeid_list_integrity(
            summary.passed_nodeids,
            summary.passed_count,
            "passed_nodeids",
            "passed_count",
        )
    )
    if len(summary.deselected_nodeids) != summary.deselected_count:
        errors.append(
            f"[pytest] Audit internal inconsistency: deselected_nodeids length "
            f"({len(summary.deselected_nodeids)}) != deselected_count "
            f"({summary.deselected_count})"
        )
    if len(summary.teardown_skipped_nodeids) != summary.teardown_skipped_count:
        errors.append(
            f"[pytest] Audit internal inconsistency: teardown_skipped_nodeids length "
            f"({len(summary.teardown_skipped_nodeids)}) != teardown_skipped_count "
            f"({summary.teardown_skipped_count})"
        )

    # Detect silent item deletion or replacement during pytest_collection_modifyitems
    initial_counter = Counter(summary.initial_collected_nodeids)
    final_counter = Counter(summary.collected_nodeids)
    if initial_counter != final_counter:
        dropped = sorted(set(initial_counter) - set(final_counter))
        added_or_changed = sorted(
            nid
            for nid, cnt in final_counter.items()
            if initial_counter.get(nid, 0) != cnt
        )
        errors.append(
            "[pytest] Collected nodeids mutated during collection hooks: "
            f"dropped={dropped}, changed_or_duplicated={added_or_changed}"
        )

    # Exact full-nodeid set identity across collected, executed, and cleanly passed
    collected_set = set(summary.collected_nodeids)
    executed_set = set(summary.executed_nodeids)
    passed_set = set(summary.passed_nodeids)

    if executed_set != collected_set:
        not_executed = sorted(collected_set - executed_set)
        unexpected_executed = sorted(executed_set - collected_set)
        errors.append(
            "[pytest] Executed full nodeids diverge from collected nodeids: "
            f"not_executed={not_executed}, unexpected_executed={unexpected_executed}"
        )
    if passed_set != executed_set:
        not_passed = sorted(executed_set - passed_set)
        passed_without_exec = sorted(passed_set - executed_set)
        errors.append(
            "[pytest] Passed full nodeids diverge from executed nodeids: "
            f"not_passed={not_passed}, passed_without_exec={passed_without_exec}"
        )
    if passed_set != collected_set:
        missing_from_passed = sorted(collected_set - passed_set)
        extra_passed = sorted(passed_set - collected_set)
        errors.append(
            "[pytest] Passed full nodeids diverge from collected nodeids: "
            f"missing={missing_from_passed}, unexpected={extra_passed}"
        )

    # Count ONLY distinct cleanly passed full nodeids per base function so duplicated
    # parameter executions can NEVER mask an omitted parametrized test case.
    distinct_passed_base_counts: Counter[str] = Counter(
        _base_node_key(nid) for nid in passed_set
    )
    passed_files = {base.split("::", 1)[0] for base in distinct_passed_base_counts}

    for exp_fn in expected_tests:
        actual_cases = distinct_passed_base_counts.get(exp_fn.node_key, 0)
        if actual_cases == 0:
            errors.append(
                f"[pytest] Expected test function was not executed/passed: "
                f"{exp_fn.node_key}"
            )
        elif actual_cases < exp_fn.min_cases:
            errors.append(
                f"[pytest] Parametrized test {exp_fn.node_key} passed only "
                f"{actual_cases} distinct case(s), expected at least "
                f"{exp_fn.min_cases}"
            )

    for ref in required_test_refs:
        key = f"{ref.path}::{ref.symbol}"
        if distinct_passed_base_counts.get(key, 0) == 0:
            errors.append(
                f"[pytest] Rule-mapped required test did not cleanly pass: {key}"
            )

    for rel_file in core_test_files:
        norm = rel_file.replace("\\", "/")
        if norm not in passed_files:
            errors.append(
                f"[pytest] Core test file had zero cleanly passed tests: {norm}"
            )

    return errors, summary
