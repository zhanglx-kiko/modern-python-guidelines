"""Compliant packaging metadata, test-gate evidence, and AI agent reporting patterns.

Covers PY-PKG-001, PY-TST-001, and PY-AGT-001.
"""

from __future__ import annotations

import re
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass

_VERSION = r"[0-9]+(?:\.[0-9]+)*"
_CONSTRAINT = re.compile(rf"(>=|>|<=|<|!=|==)\s*({_VERSION})(\.\*)?")
_DEPENDENCY = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?\s*(.*)")


def _constraints(raw: str) -> list[tuple[str, bool]] | None:
    """Recognize simple numeric clauses only. The bool denotes a wildcard."""
    parsed = []
    for clause in raw.split(","):
        match = _CONSTRAINT.fullmatch(clause.strip())
        if not match or (match[3] and match[1] not in ("==", "!=")):
            return None
        parsed.append((match[1], bool(match[3])))
    return parsed


def audit_library_pyproject_metadata(raw_toml: str) -> list[str]:
    """PY-PKG-001. Screen simple specifiers, without solving ranges or evaluating markers.

    Report unsupported forms for review. Check license presence only.
    """
    project = tomllib.loads(raw_toml).get("project")
    if not isinstance(project, dict):
        return ["missing [project] table"]
    issues: list[str] = []
    req_py = project.get("requires-python")
    if not isinstance(req_py, str) or not req_py.strip():
        issues.append("missing requires-python declaration")
    elif (bounds := _constraints(req_py)) is None:
        issues.append("undetermined requires-python bounds")
    else:
        if not any(op in (">=", ">", "==") for op, _ in bounds):
            issues.append("missing requires-python lower bound")
        if any(op in ("<=", "<", "==") for op, _ in bounds):
            issues.append("review upper requires-python cap")

    deps = project.get("dependencies", [])
    if not isinstance(deps, list):
        issues.append("undetermined dependencies")
    else:
        for index, item in enumerate(deps):
            # Direct references and extras are outside this example's grammar.
            spec = item.partition(";")[0].strip() if isinstance(item, str) else ""
            match = _DEPENDENCY.fullmatch(spec)
            if match and not match[1]:
                continue
            clauses = _constraints(match[1]) if match else None
            if clauses is None:
                issues.append(f"undetermined dependency at index {index}")
            elif ("==", False) in clauses:
                issues.append(f"hard-pinned runtime dependency at index {index}")

    lic = project.get("license")
    if not isinstance(lic, str) or not lic.strip():
        issues.append("missing SPDX license string in [project].license")

    return issues


@dataclass(frozen=True, slots=True)
class GateExecutionEvidence:
    """Structured execution record proving real tests ran rather than collect-only."""

    exit_code: int
    collected_count: int
    executed_count: int
    passed_count: int
    failed_count: int
    skipped_count: int
    deselected_count: int


def verify_test_gate_evidence(evidence: GateExecutionEvidence) -> list[str]:
    """Verify real test execution evidence instead of trusting exit code 0 alone.

    Ref: PY-TST-001. Rejects zero-collected, collect-only (``executed_count == 0``),
    deselected subsets, unexpected skips, and count mismatches even when exit
    code is ``0``.
    """
    errors: list[str] = []
    if any(
        type(value) is not int or value < 0
        for value in (
            evidence.exit_code,
            evidence.collected_count,
            evidence.executed_count,
            evidence.passed_count,
            evidence.failed_count,
            evidence.skipped_count,
            evidence.deselected_count,
        )
    ):
        return ["gate evidence must contain non-negative integer counts and status"]
    if evidence.exit_code != 0:
        errors.append(f"non-zero exit code: {evidence.exit_code}")
    if evidence.collected_count < 1:
        errors.append("no tests collected")
    if evidence.executed_count < 1:
        errors.append("zero tests executed (collect-only or aborted run)")
    if evidence.deselected_count > 0:
        errors.append(f"unexpected deselected tests: {evidence.deselected_count}")
    if evidence.skipped_count > 0:
        errors.append(f"unexpected skipped tests: {evidence.skipped_count}")
    if evidence.failed_count > 0:
        errors.append(f"failed tests present: {evidence.failed_count}")
    if evidence.executed_count != evidence.collected_count:
        errors.append(
            f"executed_count ({evidence.executed_count}) != "
            f"collected_count ({evidence.collected_count})"
        )
    if evidence.passed_count != evidence.executed_count:
        errors.append(
            f"passed_count ({evidence.passed_count}) != "
            f"executed_count ({evidence.executed_count})"
        )
    return errors


@dataclass(frozen=True, slots=True)
class AgentVerificationReport:
    """Honest AI agent verification summary separating tested and untested targets."""

    planned_minors: tuple[str, ...]
    verified_interpreters: tuple[str, ...]
    unverified_minors: tuple[str, ...]
    commands_executed: tuple[str, ...]


def build_verification_evidence_summary(
    *,
    planned_minors: Sequence[str],
    verified_interpreters: Sequence[str],
    commands_executed: Sequence[str],
) -> AgentVerificationReport:
    """PY-AGT-001. Validate reported scope and syntax. Execution needs separate evidence."""
    if not commands_executed or any(
        not command.strip() for command in commands_executed
    ):
        raise ValueError("expected non-empty command records")
    minor_pattern = r"[1-9][0-9]*\.(?:0|[1-9][0-9]*)"
    if not planned_minors or any(
        not re.fullmatch(minor_pattern, m) for m in planned_minors
    ):
        raise ValueError("expected planned MAJOR.MINOR versions")
    verified_minors: set[str] = set()
    for entry in verified_interpreters:
        match = re.fullmatch(rf"({minor_pattern})\.(?:0|[1-9][0-9]*)", entry)
        if not match:
            raise ValueError(
                "expected exact MAJOR.MINOR.MICRO without pre-release or suffix"
            )
        if match[1] not in planned_minors:
            raise ValueError("verified interpreter outside planned scope")
        verified_minors.add(match[1])

    unverified = tuple(
        minor for minor in planned_minors if minor not in verified_minors
    )
    return AgentVerificationReport(
        planned_minors=tuple(planned_minors),
        verified_interpreters=tuple(verified_interpreters),
        unverified_minors=unverified,
        commands_executed=tuple(commands_executed),
    )
