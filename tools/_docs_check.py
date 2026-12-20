"""Structured documentation and license contract verifier (P2-01 & Apache 2.0)."""

from __future__ import annotations

import hashlib
import json
import re
import tomllib
from collections.abc import Sequence
from pathlib import Path

from examples.replenishment.importer import (
    UNITS_PER_BOX,
    ImportErrorRecord,
    ImportReport,
    ReplenishmentRecord,
    import_replenishment_file,
)
from tools._common import read_utf8_text
from tools._rules import (
    CHAPTER_CATALOG,
    CHAPTER_FILES,
    LEVEL_EN,
    ExampleRef,
    RuleSpec,
    RuleValidationError,
    TestRef,
    load_all_rules,
)
from tools._version import read_handbook_version, render_version_line

# Canonical Apache License 2.0 full text integrity (LF, UTF-8 without BOM).
APACHE_2_0_LICENSE_SHA256 = (
    "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4"
)
APACHE_2_0_LICENSE_BYTES = 11357

EXPECTED_FLOOR_VERSIONS: tuple[str, ...] = ("3.11",)
EXPECTED_PLANNED_MINORS: tuple[str, ...] = (
    "3.11",
    "3.12",
    "3.13",
    "3.14",
    "3.15",
    "3.16",
)
EXPECTED_VERIFIED_PATCHES: tuple[str, ...] = ("3.11.18", "3.14.11", "3.15.3")
EXPECTED_UNVERIFIED_MINORS: tuple[str, ...] = ("3.12", "3.13")

_MD_LINK_RE = re.compile(r"^\[([^\]]+)\]\(([^)]+)\)$")
_BACKTICK_INT_RE = re.compile(r"^`?(\d+)`?$")
_BACKTICK_SPAN_RE = re.compile(r"`([^`]+)`")
_DEV_PIN_RE = re.compile(r"^([a-zA-Z0-9_-]+)==([0-9][0-9a-zA-Z._-]*)$")
# Capture FULL PEP 440 / pre-release / suffixed version identifiers (e.g.
# "3.15.3rc1", "3.15.3b1", "3.15.3.dev0", "3.15.30") instead of truncating at
# digits so pre-release versions can never masquerade as final releases.
_FULL_VERSION_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9._-])\d+\.\d+(?:\.\d+)?(?:[._+-]?[A-Za-z0-9]+)*"
)
_PRERELEASE_WORD_RE = re.compile(
    r"(?<![A-Za-z])(?:rc\d*|alpha\d*|beta\d*|dev\d*|pre\d*|a\d+|b\d+)(?![A-Za-z])",
    re.IGNORECASE,
)
_SUCCEEDED_COUNT_RE = re.compile(r"\bsucceeded_count\s*=\s*(\d+)\b")
_FAILED_COUNT_RE = re.compile(r"\bfailed_count\s*=\s*(\d+)\b")
_MIXED_OK_ZH_RE = re.compile(r"^`([^`]+)`\s*[，,]\s*`(\d+)`\s*件$")
_MIXED_OK_EN_RE = re.compile(r"^`([^`]+)`\s*,\s*`(\d+)`\s*units$")
_MIXED_ERR_RE = re.compile(r"^`([a-z0-9_]+)`$")

EXPECTED_VERSION_ROW_LABELS_ZH: tuple[str, str, str, str] = (
    "通用源码最低兼容版本",
    "规划支持定位（凌霄版工程决策，Python 官方无 LTS 制度）",
    "当前实测验证解释器",
    "当前未实际验证范围",
)
EXPECTED_VERSION_ROW_LABELS_EN: tuple[str, str, str, str] = (
    "Minimum generic source floor",
    "Lingxiao baseline positioning (engineering decision; CPython has no official LTS)",
    "Verified Interpreters",
    "Not Verified in Current Matrix",
)
EXPECTED_VERSION_POLICY_VERIFIED_MAP: dict[str, str] = {
    "3.11": "3.11.18",
    "3.14": "3.14.11",
    "3.15": "3.15.3",
}


def _extract_section_body(text: str, heading_prefix: str) -> str | None:
    lines = text.splitlines()
    start_idx: int | None = None
    start_level = 0
    for idx, line in enumerate(lines):
        if line.startswith("#") and heading_prefix in line:
            start_level = len(line) - len(line.lstrip("#"))
            start_idx = idx + 1
            break
    if start_idx is None:
        return None
    out: list[str] = []
    for line in lines[start_idx:]:
        if line.startswith("#"):
            lvl = len(line) - len(line.lstrip("#"))
            if lvl <= start_level:
                break
        out.append(line)
    return "\n".join(out)


def _parse_first_markdown_table(section_body: str) -> list[list[str]]:
    rows: list[list[str]] = []
    in_table = False
    for raw_line in section_body.splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            in_table = True
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            rows.append(cells)
        elif in_table:
            break
    if len(rows) < 3:
        return []
    # Skip header (rows[0]) and alignment separator (rows[1])
    return rows[2:]


def _extract_version_tokens(text: str) -> list[str]:
    return _FULL_VERSION_TOKEN_RE.findall(text)


def _verify_verified_interpreters_cell(
    filename: str,
    cell: str,
) -> list[str]:
    """Verify exact final CPython interpreter identifiers in a verified-versions cell."""
    errors: list[str] = []
    tokens = tuple(_extract_version_tokens(cell))
    if tokens != EXPECTED_VERIFIED_PATCHES:
        errors.append(
            f"[Docs] {filename} verified interpreters full version tokens {tokens!r} "
            f"must exactly equal {EXPECTED_VERIFIED_PATCHES!r} "
            "(pre-release suffixes or extra versions are not permitted)"
        )
    backtick_interpreters = tuple(
        span for span in _BACKTICK_SPAN_RE.findall(cell) if span.startswith("CPython ")
    )
    expected_interpreters = tuple(f"CPython {v}" for v in EXPECTED_VERIFIED_PATCHES)
    if backtick_interpreters != expected_interpreters:
        errors.append(
            f"[Docs] {filename} verified interpreter identifiers "
            f"{backtick_interpreters!r} must exactly equal {expected_interpreters!r}"
        )
    if "final" not in cell.lower():
        errors.append(
            f"[Docs] {filename} verified interpreters cell must explicitly specify "
            "`final` release level"
        )
    prerelease = _PRERELEASE_WORD_RE.findall(cell)
    if prerelease:
        errors.append(
            f"[Docs] {filename} verified interpreters cell must not contain "
            f"pre-release indicator(s): {prerelease!r}"
        )
    return errors


def _load_pyproject_pins(repo_root: Path) -> tuple[str, dict[str, str], list[str]]:
    errors: list[str] = []
    pyproject_path = repo_root / "pyproject.toml"
    try:
        data = tomllib.loads(read_utf8_text(pyproject_path))
    except (OSError, tomllib.TOMLDecodeError, ValueError) as exc:
        return "", {}, [f"[Docs] Failed to parse pyproject.toml: {exc}"]

    project = data.get("project")
    if not isinstance(project, dict):
        return "", {}, ["[Docs] pyproject.toml missing [project] table"]

    if project.get("license") != "Apache-2.0":
        errors.append(
            f"[License] pyproject.toml [project].license must be 'Apache-2.0', "
            f"got {project.get('license')!r}"
        )
    lic_files = project.get("license-files")
    if lic_files != ["LICENSE"]:
        errors.append(
            f"[License] pyproject.toml [project].license-files must be ['LICENSE'], "
            f"got {lic_files!r}"
        )

    tool_uv = data.get("tool", {}).get("uv", {})
    uv_req = tool_uv.get("required-version", "") if isinstance(tool_uv, dict) else ""
    if not isinstance(uv_req, str) or not uv_req:
        errors.append("[Docs] pyproject.toml missing [tool.uv].required-version")
        uv_req = ""

    dev_pins: dict[str, str] = {}
    dep_groups = data.get("dependency-groups", {})
    dev_list = dep_groups.get("dev", []) if isinstance(dep_groups, dict) else []
    if isinstance(dev_list, list):
        for item in dev_list:
            if isinstance(item, str):
                m = _DEV_PIN_RE.match(item.strip())
                if m:
                    dev_pins[m.group(1).lower()] = m.group(2)

    return uv_req, dev_pins, errors


def _verify_license_file(repo_root: Path) -> list[str]:
    """Verify full byte-exact Apache License 2.0 text integrity without sibling repos."""
    lic_path = repo_root / "LICENSE"
    if not lic_path.is_file():
        return ["[License] Missing root LICENSE file"]

    raw = lic_path.read_bytes()
    actual_sha = hashlib.sha256(raw).hexdigest()
    errors: list[str] = []
    if len(raw) != APACHE_2_0_LICENSE_BYTES:
        errors.append(
            f"[License] Root LICENSE byte length {len(raw)} != expected canonical "
            f"Apache License 2.0 length {APACHE_2_0_LICENSE_BYTES}"
        )
    if actual_sha != APACHE_2_0_LICENSE_SHA256:
        errors.append(
            f"[License] Root LICENSE SHA-256 {actual_sha} != expected canonical "
            f"Apache License 2.0 digest {APACHE_2_0_LICENSE_SHA256}"
        )
    try:
        text = read_utf8_text(lic_path)
    except (UnicodeDecodeError, ValueError) as exc:
        errors.append(f"[License] Root LICENSE encoding error: {exc}")
        return errors
    if "END OF TERMS AND CONDITIONS" not in text:
        errors.append(
            "[License] Root LICENSE is truncated (missing 'END OF TERMS AND CONDITIONS')"
        )
    return errors


def _check_chapter_evidence(
    text: str, chapter: int, rules: Sequence[RuleSpec]
) -> list[str]:
    """Check only explicit evidence rows against the AST-validated rule references."""
    errors: list[str] = []
    prefix = "> **实测依据** "
    by_link = {
        f"[{r.rule_id}](../rules/{r.rule_id}.md)": r
        for r in rules
        if r.chapter_number == chapter
    }
    for line_no, line in enumerate(text.splitlines(), 1):
        if not line.startswith(prefix.rstrip()):
            continue
        location = f"[Docs] {CHAPTER_FILES[chapter]}:{line_no} evidence"
        link, *refs = line.removeprefix(prefix).split(" · ")
        rule = by_link.get(link)
        if rule is None or len(refs) != 3:
            errors.append(f"{location}: invalid rule, chapter or reference count")
            continue
        groups: tuple[Sequence[ExampleRef | TestRef], ...] = (
            rule.compliant_examples,
            rule.violation_examples,
            rule.behavior_tests,
        )
        for role, actual, items in zip(
            ("compliant", "violation", "test"),
            refs,
            groups,
            strict=True,
        ):
            if actual not in {f"[`{ref.symbol}`](../../{ref.path})" for ref in items}:
                errors.append(f"{location}: {role} does not match {rule.rule_id}")
    return errors


def _verify_handbook_navigation_and_chapters(
    repo_root: Path,
    rules: Sequence[RuleSpec],
) -> list[str]:
    """Verify all 24 chapter files, handbook/README.md chapter nav, and dynamic rule index."""
    errors: list[str] = []
    chapters_dir = repo_root / "handbook" / "chapters"
    if not chapters_dir.is_dir():
        return ["[Docs] Missing handbook/chapters directory"]

    expected_rel_set = set(CHAPTER_FILES.values())
    actual_rel_set = {
        p.relative_to(repo_root).as_posix() for p in sorted(chapters_dir.glob("*.md"))
    }
    missing_chapters = sorted(expected_rel_set - actual_rel_set)
    extra_chapters = sorted(actual_rel_set - expected_rel_set)
    if missing_chapters:
        errors.append(f"[Docs] Missing handbook chapter file(s): {missing_chapters}")
    if extra_chapters:
        errors.append(f"[Docs] Unexpected unlisted chapter file(s): {extra_chapters}")

    for ch_num, rel_path in CHAPTER_FILES.items():
        ch_file = repo_root / rel_path
        if not ch_file.is_file():
            continue
        text = read_utf8_text(ch_file)
        errors.extend(_check_chapter_evidence(text, ch_num, rules))
        first_line = text.splitlines()[0].strip()
        expected_h1 = f"# {CHAPTER_CATALOG[ch_num][0]}"
        if first_line != expected_h1:
            errors.append(
                f"[Docs] {rel_path} H1 heading {first_line!r} != canonical {expected_h1!r}"
            )

    rules_by_chapter: dict[int, list[RuleSpec]] = {}
    for rule in rules:
        rules_by_chapter.setdefault(rule.chapter_number, []).append(rule)

    readme = read_utf8_text(repo_root / "handbook" / "README.md")
    nav_body = _extract_section_body(readme, "全书 24 章完整导航")
    if nav_body is None:
        errors.append("[Docs] handbook/README.md missing '全书 24 章完整导航' section")
    else:
        rows = _parse_first_markdown_table(nav_body)
        if len(rows) != 24:
            errors.append(
                f"[Docs] handbook/README.md 24-chapter nav expected 24 rows, found {len(rows)}"
            )
        else:
            for idx, row in enumerate(rows, start=1):
                if len(row) < 3:
                    errors.append(
                        f"[Docs] handbook/README.md chapter nav row {idx} malformed"
                    )
                    continue
                expected_full = CHAPTER_CATALOG[idx][0]
                expected_topic = expected_full.split(" ", 1)[1]
                expected_link = f"./chapters/{Path(CHAPTER_FILES[idx]).name}"
                link_m = _MD_LINK_RE.match(row[1])
                if row[0] != f"第{idx}章":
                    errors.append(
                        f"[Docs] handbook/README.md chapter nav row {idx} label "
                        f"{row[0]!r} != '第{idx}章'"
                    )
                if (
                    not link_m
                    or link_m.group(1) != expected_topic
                    or link_m.group(2) != expected_link
                ):
                    errors.append(
                        f"[Docs] handbook/README.md chapter {idx} link cell {row[1]!r} "
                        f"must be [{expected_topic}]({expected_link})"
                    )
                ch_rules = rules_by_chapter.get(idx, [])
                expected_rules_cell = (
                    "、".join(
                        f"[{r.rule_id}](./rules/{r.rule_id}.md)" for r in ch_rules
                    )
                    if ch_rules
                    else "—"
                )
                if row[2] != expected_rules_cell:
                    errors.append(
                        f"[Docs] handbook/README.md chapter {idx} linked rules cell "
                        f"{row[2]!r} != expected {expected_rules_cell!r}"
                    )

    rules_body = _extract_section_body(readme, "正式规则索引")
    if rules_body is None:
        errors.append("[Docs] handbook/README.md missing '正式规则索引' section")
    else:
        rule_rows = _parse_first_markdown_table(rules_body)
        if len(rule_rows) != len(rules):
            errors.append(
                f"[Docs] handbook/README.md rules index has {len(rule_rows)} row(s), "
                f"expected {len(rules)}"
            )
        else:
            for row, rule in zip(rule_rows, rules):
                if len(row) < 5:
                    errors.append(
                        f"[Docs] handbook/README.md malformed rule index row: {row}"
                    )
                    continue
                expected_link = f"./rules/{rule.rule_id}.md"
                link_m = _MD_LINK_RE.match(row[0])
                if (
                    not link_m
                    or link_m.group(1) != rule.rule_id
                    or link_m.group(2) != expected_link
                ):
                    errors.append(
                        f"[Docs] handbook/README.md rule cell {row[0]!r} must be "
                        f"[{rule.rule_id}]({expected_link})"
                    )
                expected_level = f"【{rule.level_zh}】"
                if row[1] != expected_level:
                    errors.append(
                        f"[Docs] handbook/README.md rule {rule.rule_id} level "
                        f"{row[1]!r} != {expected_level!r}"
                    )
                if row[2] != rule.chapter_zh:
                    errors.append(
                        f"[Docs] handbook/README.md rule {rule.rule_id} chapter "
                        f"{row[2]!r} != {rule.chapter_zh!r}"
                    )
                if row[3].strip("`") != rule.python_scope:
                    errors.append(
                        f"[Docs] handbook/README.md rule {rule.rule_id} scope "
                        f"{row[3]!r} != {rule.python_scope!r}"
                    )

    return errors


def _verify_version_policy_doc(repo_root: Path) -> list[str]:
    """Verify handbook/version-policy.md Section 6 verified vs unverified table."""
    errors: list[str] = []
    vp_text = read_utf8_text(repo_root / "handbook" / "version-policy.md")
    sec6 = _extract_section_body(vp_text, "规划支持范围与当前实际验证边界")
    if sec6 is None:
        return [
            "[Docs] handbook/version-policy.md missing '规划支持范围与当前实际验证边界' section"
        ]
    rows = _parse_first_markdown_table(sec6)
    if len(rows) != len(EXPECTED_PLANNED_MINORS):
        return [
            f"[Docs] handbook/version-policy.md Section 6 expected "
            f"{len(EXPECTED_PLANNED_MINORS)} rows, got {len(rows)}"
        ]

    verified_patches_found: list[str] = []
    unverified_minors_found: list[str] = []
    for row, expected_minor in zip(rows, EXPECTED_PLANNED_MINORS):
        if len(row) < 3:
            errors.append(
                f"[Docs] handbook/version-policy.md Section 6 malformed row: {row}"
            )
            continue
        series = row[0].strip("`")
        boundary_cell = row[2]
        if series != expected_minor:
            errors.append(
                f"[Docs] handbook/version-policy.md Section 6 row series {series!r} "
                f"!= expected {expected_minor!r}"
            )
        tokens = _extract_version_tokens(boundary_cell)
        if series in EXPECTED_VERSION_POLICY_VERIFIED_MAP:
            expected_patch = EXPECTED_VERSION_POLICY_VERIFIED_MAP[series]
            expected_tag = f"`CPython {expected_patch} (final)`"
            if "当前实测目标" not in boundary_cell or expected_tag not in boundary_cell:
                errors.append(
                    f"[Docs] handbook/version-policy.md Section 6 row {series} must "
                    f"declare 当前实测目标 with exact {expected_tag}, "
                    f"got {boundary_cell!r}"
                )
            if tokens != [expected_patch]:
                errors.append(
                    f"[Docs] handbook/version-policy.md Section 6 row {series} "
                    f"version tokens {tokens!r} != [{expected_patch!r}]"
                )
            prerelease = _PRERELEASE_WORD_RE.findall(boundary_cell)
            if prerelease:
                errors.append(
                    f"[Docs] handbook/version-policy.md Section 6 verified row "
                    f"{series} must not contain pre-release indicator(s): {prerelease!r}"
                )
            verified_patches_found.extend(tokens)
        elif series in EXPECTED_UNVERIFIED_MINORS:
            if "当前未实际验证" not in boundary_cell:
                errors.append(
                    f"[Docs] handbook/version-policy.md Section 6 row {series} must "
                    f"explicitly state '当前未实际验证', got {boundary_cell!r}"
                )
            if tokens:
                errors.append(
                    f"[Docs] handbook/version-policy.md unverified row {series} "
                    f"must not list verified patch versions: {tokens}"
                )
            unverified_minors_found.append(series)
        else:
            if "不纳入当前实测" not in boundary_cell:
                errors.append(
                    f"[Docs] handbook/version-policy.md Section 6 dev row {series} "
                    f"must explicitly state '不纳入当前实测', got {boundary_cell!r}"
                )
            if tokens:
                errors.append(
                    f"[Docs] handbook/version-policy.md dev row {series} must not "
                    f"list verified patch versions: {tokens}"
                )

    if tuple(verified_patches_found) != EXPECTED_VERIFIED_PATCHES:
        errors.append(
            f"[Docs] handbook/version-policy.md verified patches "
            f"{verified_patches_found!r} != expected {list(EXPECTED_VERIFIED_PATCHES)!r}"
        )
    if tuple(unverified_minors_found) != EXPECTED_UNVERIFIED_MINORS:
        errors.append(
            f"[Docs] handbook/version-policy.md unverified minors "
            f"{unverified_minors_found!r} != expected {list(EXPECTED_UNVERIFIED_MINORS)!r}"
        )
    return errors


def _verify_mixed_table(
    filename: str,
    mixed_body: str,
    raw_mixed_lines: Sequence[str],
    mixed_report: ImportReport,
    *,
    is_english: bool,
) -> list[str]:
    errors: list[str] = []

    succ_matches = _SUCCEEDED_COUNT_RE.findall(mixed_body)
    if len(succ_matches) != 1 or int(succ_matches[0]) != mixed_report.succeeded_count:
        errors.append(
            f"[Docs] {filename} mixed.jsonl succeeded_count parsed as {succ_matches!r}, "
            f"expected exactly [{mixed_report.succeeded_count!r}]"
        )

    fail_matches = _FAILED_COUNT_RE.findall(mixed_body)
    if len(fail_matches) != 1 or int(fail_matches[0]) != mixed_report.failed_count:
        errors.append(
            f"[Docs] {filename} mixed.jsonl failed_count parsed as {fail_matches!r}, "
            f"expected exactly [{mixed_report.failed_count!r}]"
        )

    outcome_by_line: dict[int, ReplenishmentRecord | ImportErrorRecord] = {}
    for rec in mixed_report.records:
        outcome_by_line[rec.line_number] = rec
    for err in mixed_report.errors:
        outcome_by_line[err.line_number] = err

    rows = _parse_first_markdown_table(mixed_body)
    if len(rows) != len(raw_mixed_lines):
        errors.append(
            f"[Docs] {filename} mixed.jsonl table has {len(rows)} row(s), "
            f"expected {len(raw_mixed_lines)}"
        )
        return errors

    ok_re = _MIXED_OK_EN_RE if is_english else _MIXED_OK_ZH_RE

    for idx, (row, expected_raw_line) in enumerate(zip(rows, raw_mixed_lines), start=1):
        if len(row) != 4:
            errors.append(
                f"[Docs] {filename} mixed.jsonl row {idx} expected 4 columns, "
                f"got {len(row)}: {row}"
            )
            continue

        line_match = _BACKTICK_INT_RE.fullmatch(row[0])
        if line_match is None or int(line_match.group(1)) != idx:
            errors.append(
                f"[Docs] {filename} mixed.jsonl row {idx} line cell {row[0]!r} "
                f"must equal `{idx}`"
            )

        raw_cell = row[1].strip()
        if not (raw_cell.startswith("`") and raw_cell.endswith("`")):
            errors.append(
                f"[Docs] {filename} mixed.jsonl row {idx} raw input must be backticked: "
                f"{raw_cell!r}"
            )
        else:
            doc_raw_json = raw_cell[1:-1]
            if doc_raw_json != expected_raw_line:
                errors.append(
                    f"[Docs] {filename} mixed.jsonl row {idx} raw input "
                    f"{doc_raw_json!r} != examples/data/mixed.jsonl {expected_raw_line!r}"
                )

        status_cell = row[2].strip("`")
        result_cell = row[3].strip()
        expected_outcome = outcome_by_line.get(idx)
        if expected_outcome is None:
            errors.append(
                f"[Docs] {filename} mixed.jsonl row {idx} has no matching importer outcome"
            )
            continue

        if isinstance(expected_outcome, ReplenishmentRecord):
            if status_cell != "ok":
                errors.append(
                    f"[Docs] {filename} mixed.jsonl row {idx} status {status_cell!r} "
                    "!= 'ok'"
                )
            ok_match = ok_re.fullmatch(result_cell)
            if ok_match is None:
                errors.append(
                    f"[Docs] {filename} mixed.jsonl row {idx} result cell "
                    f"{result_cell!r} does not match expected format for ok record"
                )
            else:
                doc_sku = ok_match.group(1)
                doc_units = int(ok_match.group(2))
                if doc_sku != expected_outcome.sku:
                    errors.append(
                        f"[Docs] {filename} mixed.jsonl row {idx} SKU {doc_sku!r} "
                        f"!= expected {expected_outcome.sku!r}"
                    )
                if doc_units != expected_outcome.units:
                    errors.append(
                        f"[Docs] {filename} mixed.jsonl row {idx} units {doc_units} "
                        f"!= expected {expected_outcome.units} "
                        f"(boxes={expected_outcome.boxes} * {UNITS_PER_BOX})"
                    )
            # Cross-check raw JSON boxes matches importer boxes
            try:
                parsed_input: object = json.loads(expected_raw_line)
            except json.JSONDecodeError:
                parsed_input = None
            if (
                not isinstance(parsed_input, dict)
                or parsed_input.get("boxes") != expected_outcome.boxes
            ):
                errors.append(
                    f"[Docs] {filename} mixed.jsonl row {idx} boxes mismatch with sample file"
                )
        else:
            if status_cell != "error":
                errors.append(
                    f"[Docs] {filename} mixed.jsonl row {idx} status {status_cell!r} "
                    "!= 'error'"
                )
            err_match = _MIXED_ERR_RE.fullmatch(result_cell)
            if err_match is None or err_match.group(1) != expected_outcome.code.value:
                errors.append(
                    f"[Docs] {filename} mixed.jsonl row {idx} error code cell "
                    f"{result_cell!r} != expected `{expected_outcome.code.value}`"
                )

    return errors


def _verify_single_readme(
    repo_root: Path,
    filename: str,
    rules: Sequence[RuleSpec],
    uv_req: str,
    dev_pins: dict[str, str],
    raw_mixed_lines: Sequence[str],
    mixed_report: ImportReport,
    *,
    is_english: bool,
) -> list[str]:
    errors: list[str] = []
    text = read_utf8_text(repo_root / filename)

    # 1. Status, License, no hardcoded local D:\Python path
    try:
        version = read_handbook_version(repo_root)
        if render_version_line(text, version, filename) != text:
            errors.append(f"[Docs] {filename} handbook version mismatch")
    except ValueError as exc:
        errors.append(f"[Docs] {filename}: {exc}")
    if "Apache License 2.0" not in text:
        errors.append(f"[Docs] {filename} missing Apache License 2.0 declaration")
    if "](./LICENSE)" not in text:
        errors.append(f"[Docs] {filename} missing clickable link to ./LICENSE")
    if "d:\\python" in text.lower():
        errors.append(f"[Docs] {filename} must not hardcode machine-local D:\\Python")

    # 2. Rules table exact 1:1 parity with SSOT handbook/rules/*.md
    rules_heading = "Implemented Formal Rules" if is_english else "已实现的正式规则"
    rules_body = _extract_section_body(text, rules_heading)
    if rules_body is None:
        errors.append(f"[Docs] {filename} missing rules section ({rules_heading!r})")
    else:
        rows = _parse_first_markdown_table(rules_body)
        if len(rows) != len(rules):
            errors.append(
                f"[Docs] {filename} rules table has {len(rows)} row(s), "
                f"expected {len(rules)}"
            )
        else:
            for row, rule in zip(rows, rules):
                if len(row) < 5:
                    errors.append(f"[Docs] {filename} malformed rule row: {row}")
                    continue
                link_m = _MD_LINK_RE.match(row[0])
                expected_link = f"./{rule.source_path}"
                if (
                    not link_m
                    or link_m.group(1) != rule.rule_id
                    or link_m.group(2) != expected_link
                ):
                    errors.append(
                        f"[Docs] {filename} rule link cell {row[0]!r} must be "
                        f"[{rule.rule_id}]({expected_link})"
                    )
                expected_level = (
                    LEVEL_EN[rule.level] if is_english else f"【{rule.level_zh}】"
                )
                if row[1] != expected_level:
                    errors.append(
                        f"[Docs] {filename} rule {rule.rule_id} level {row[1]!r} "
                        f"!= expected {expected_level!r}"
                    )
                expected_ch = (
                    f"Ch. {rule.chapter_number}"
                    if is_english
                    else f"第{rule.chapter_number}章"
                )
                if row[2] != expected_ch:
                    errors.append(
                        f"[Docs] {filename} rule {rule.rule_id} chapter {row[2]!r} "
                        f"!= expected {expected_ch!r}"
                    )
                if row[3].strip("`") != rule.python_scope:
                    errors.append(
                        f"[Docs] {filename} rule {rule.rule_id} scope {row[3]!r} "
                        f"!= expected {rule.python_scope!r}"
                    )

    # 3. Exact Python version policy & verified vs unverified boundary table
    # Verifies every row's identity label, full PEP 440 version tokens (no
    # pre-release suffixes in verified rows), and distinct verified/unverified roles.
    ver_heading = (
        "Python Version Policy & Verified Scope"
        if is_english
        else "Python 版本规划与实际验证范围"
    )
    ver_body = _extract_section_body(text, ver_heading)
    if ver_body is None:
        errors.append(f"[Docs] {filename} missing version policy section")
    else:
        ver_rows = _parse_first_markdown_table(ver_body)
        expected_labels = (
            EXPECTED_VERSION_ROW_LABELS_EN
            if is_english
            else EXPECTED_VERSION_ROW_LABELS_ZH
        )
        if len(ver_rows) != len(expected_labels):
            errors.append(
                f"[Docs] {filename} version policy table expected "
                f"{len(expected_labels)} rows, got {len(ver_rows)}"
            )
        elif any(len(r) != 2 for r in ver_rows):
            errors.append(
                f"[Docs] {filename} version policy table rows must have 2 columns"
            )
        else:
            actual_labels = tuple(r[0].strip() for r in ver_rows)
            if len(set(actual_labels)) != len(actual_labels):
                errors.append(
                    f"[Docs] {filename} version policy table contains duplicate row "
                    f"labels: {actual_labels!r}"
                )
            for idx, (actual_lbl, expected_lbl) in enumerate(
                zip(actual_labels, expected_labels), start=1
            ):
                if actual_lbl != expected_lbl:
                    errors.append(
                        f"[Docs] {filename} version policy row {idx} label "
                        f"{actual_lbl!r} != expected {expected_lbl!r}"
                    )

            floor_tokens = tuple(sorted(set(_extract_version_tokens(ver_rows[0][1]))))
            if floor_tokens != EXPECTED_FLOOR_VERSIONS:
                errors.append(
                    f"[Docs] {filename} minimum source floor versions {floor_tokens!r} "
                    f"!= expected {EXPECTED_FLOOR_VERSIONS!r}"
                )
            planned_tokens = tuple(_extract_version_tokens(ver_rows[1][1]))
            if planned_tokens != EXPECTED_PLANNED_MINORS:
                errors.append(
                    f"[Docs] {filename} planned version scope {planned_tokens!r} "
                    f"!= expected {EXPECTED_PLANNED_MINORS!r}"
                )
            errors.extend(_verify_verified_interpreters_cell(filename, ver_rows[2][1]))
            unverified_tokens = tuple(_extract_version_tokens(ver_rows[3][1]))
            if unverified_tokens != EXPECTED_UNVERIFIED_MINORS:
                errors.append(
                    f"[Docs] {filename} unverified scope {unverified_tokens!r} "
                    f"must exactly equal {EXPECTED_UNVERIFIED_MINORS!r}"
                )
            unverified_marker = "not tested" if is_english else "未实测"
            if unverified_marker not in ver_rows[3][1].lower():
                errors.append(
                    f"[Docs] {filename} unverified scope cell must explicitly state "
                    f"{unverified_marker!r}"
                )

    # 4. Core tool baseline table exact parity with pyproject.toml
    tool_heading = "Core Tool Baseline" if is_english else "核心工具基线"
    tool_body = _extract_section_body(text, tool_heading)
    if tool_body is None:
        errors.append(
            f"[Docs] {filename} missing tool baseline section ({tool_heading!r})"
        )
    else:
        tool_rows = _parse_first_markdown_table(tool_body)
        documented_tools: dict[str, str] = {}
        for row in tool_rows:
            if len(row) < 2:
                errors.append(f"[Docs] {filename} malformed tool baseline row: {row}")
                continue
            documented_tools[row[0].strip("`").lower()] = row[1].strip("`")
        expected_tools = {
            "uv": uv_req,
            "ruff": dev_pins.get("ruff", ""),
            "mypy": dev_pins.get("mypy", ""),
            "pytest": dev_pins.get("pytest", ""),
        }
        if documented_tools != expected_tools:
            errors.append(
                f"[Docs] {filename} core tool baseline {documented_tools!r} "
                f"!= pyproject.toml {expected_tools!r}"
            )

    # 5. Required runnable commands & read-only vs write separation
    for cmd_token in (
        "-m tools.verify",
        "--expected-python",
        "-m tools.generate --check",
        "-m ruff check --no-fix --no-fix-only --config pyproject.toml examples tools tests",
        "-m ruff format --check --config pyproject.toml examples tools tests fixtures",
        "-m tools.generate",
        "-m examples.replenishment examples/data/mixed.jsonl",
    ):
        if cmd_token not in text:
            errors.append(
                f"[Docs] {filename} missing required command token {cmd_token!r}"
            )

    # 6. mixed.jsonl expected counts & exact row-by-row table parity
    mixed_heading = (
        "Sample Input & Expected Output" if is_english else "混合样本预期结果"
    )
    mixed_body = _extract_section_body(text, mixed_heading)
    if mixed_body is None:
        errors.append(f"[Docs] {filename} missing mixed.jsonl expected output section")
    else:
        errors.extend(
            _verify_mixed_table(
                filename,
                mixed_body,
                raw_mixed_lines,
                mixed_report,
                is_english=is_english,
            )
        )

    # 7. CLI Exit-Code contract table must declare exact codes [0, 1, 2]
    exit_heading = "CLI Exit-Code Contract" if is_english else "CLI 退出码契约"
    exit_body = _extract_section_body(text, exit_heading)
    if exit_body is None:
        errors.append(
            f"[Docs] {filename} missing CLI exit-code table ({exit_heading!r})"
        )
    else:
        exit_rows = _parse_first_markdown_table(exit_body)
        parsed_codes: list[int] = []
        for row in exit_rows:
            if not row:
                continue
            m = _BACKTICK_INT_RE.fullmatch(row[0].strip())
            if m is None:
                errors.append(
                    f"[Docs] {filename} CLI exit-code cell is not an integer: {row[0]!r}"
                )
            else:
                parsed_codes.append(int(m.group(1)))
        if parsed_codes != [0, 1, 2]:
            errors.append(
                f"[Docs] {filename} CLI exit-code table codes {parsed_codes!r} "
                "must equal [0, 1, 2]"
            )

    return errors


def verify_docs_contracts(
    repo_root: Path,
    *,
    cli_payload: dict[str, object] | None = None,
) -> list[str]:
    """Verify structured cross-document contracts across READMEs, LICENSE, and SSOT."""
    errors: list[str] = []
    errors.extend(_verify_license_file(repo_root))
    uv_req, dev_pins, pyproj_errs = _load_pyproject_pins(repo_root)
    errors.extend(pyproj_errs)
    errors.extend(_verify_version_policy_doc(repo_root))

    try:
        rules = load_all_rules(repo_root)
    except (RuleValidationError, ValueError, OSError) as exc:
        errors.append(
            "[Docs] Cannot verify README rule tables because SSOT rules failed "
            f"validation: {exc}"
        )
        return errors

    errors.extend(_verify_handbook_navigation_and_chapters(repo_root, rules))

    mixed_path = repo_root / "examples" / "data" / "mixed.jsonl"
    raw_mixed_lines = [
        line for line in read_utf8_text(mixed_path).splitlines() if line.strip()
    ]
    mixed_report = import_replenishment_file(mixed_path)

    if cli_payload is not None:
        expected_dict = mixed_report.to_dict()
        for key in ("succeeded_count", "failed_count", "records", "errors"):
            if cli_payload.get(key) != expected_dict.get(key):
                errors.append(
                    f"[Docs] Live CLI output field {key!r} diverges from importer: "
                    f"{cli_payload.get(key)!r} != {expected_dict.get(key)!r}"
                )

    errors.extend(
        _verify_single_readme(
            repo_root,
            "README.md",
            rules,
            uv_req,
            dev_pins,
            raw_mixed_lines,
            mixed_report,
            is_english=False,
        )
    )
    errors.extend(
        _verify_single_readme(
            repo_root,
            "README_EN.md",
            rules,
            uv_req,
            dev_pins,
            raw_mixed_lines,
            mixed_report,
            is_english=True,
        )
    )

    contributing = read_utf8_text(repo_root / "CONTRIBUTING.md")
    if "Apache License 2.0" not in contributing or "](./LICENSE)" not in contributing:
        errors.append(
            "[Docs] CONTRIBUTING.md must declare Apache License 2.0 and link to ./LICENSE"
        )

    return errors
