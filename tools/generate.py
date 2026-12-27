"""Generate and validate derived rule & Skill artifacts from handbook/rules/*.md.

Usage:
    python -m tools.generate
    python -m tools.generate --check
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Sequence
from pathlib import Path

from tools._common import REPO_ROOT, safe_write_line, write_utf8_lf
from tools._rules import (
    CHAPTER_CATALOG,
    CHAPTER_FILES,
    LEVEL_EN,
    RuleSpec,
    RuleValidationError,
    load_all_rules,
)
from tools._version import UNRELEASED, read_handbook_version, render_version_line

SKILL_REF_SLICES: tuple[tuple[str, str, int, int], ...] = (
    (
        "01-foundations-types-exceptions.md",
        "Foundations, Data Models, Typing, Validation & Exceptions (Ch. 1-9)",
        1,
        9,
    ),
    (
        "02-resources-time-concurrency-db.md",
        "Resources, Files/Encoding, Time/Money, Concurrency, Net & DB (Ch. 10-16)",
        10,
        16,
    ),
    (
        "03-architecture-security-web-ai.md",
        "Architecture, Packaging, Testing, Security, Web API, Memory & AI (Ch. 17-24)",
        17,
        24,
    ),
)

# The routing cards are intentionally kept in one compact reference.  Keeping
# them outside the topic slices prevents every slice from repeating the same
# execution-layer fields for its rules.
AGENT_ROUTING_REFERENCE = "05-agent-routing.md"


def render_rules_json(rules: Sequence[RuleSpec], version: str) -> str:
    """Render deterministic JSON rule catalog with zero runtime timestamps."""
    payload: dict[str, object] = {
        "schema_version": 2,
        "project": "modern-python-guidelines",
        "handbook_version": version,
        "release_status": "unreleased" if version == UNRELEASED else "versioned",
        "license": "Apache-2.0",
        "source_of_truth": "handbook/rules",
        "verification_note": (
            "Static rule catalog and configuration mappings generated from "
            "handbook/rules/*.md. Dynamic runtime verification results are "
            "produced by tools.verify and recorded in execution outputs or "
            "delivery reports, never hardcoded here."
        ),
        "rule_count": len(rules),
        "rules": [rule.to_dict() for rule in rules],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def render_agent_routing_json(rules: Sequence[RuleSpec], version: str) -> str:
    """Render the compact routing catalog consumed by the offline AI router."""
    payload: dict[str, object] = {
        "schema_version": 1,
        "project": "modern-python-guidelines",
        "handbook_version": version,
        "source_of_truth": "handbook/rules",
        "rule_count": len(rules),
        "rules": [
            {
                "id": rule.rule_id,
                "priority": rule.agent.priority,
                "trigger_terms": list(rule.agent.trigger_terms),
            }
            for rule in rules
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def render_rules_en_md(rules: Sequence[RuleSpec], version: str) -> str:
    """Render deterministic English rule quick reference from Chinese rule files."""
    lines: list[str] = [
        "# Modern Python Guidelines — English Rule Quick Reference",
        "",
        "<!-- Generated automatically by `python -m tools.generate`. "
        "Do not edit manually. -->",
        "",
        f"- **Status**: `{version}`",
        "- **License**: [Apache License 2.0](../LICENSE)",
        "- **Single Source of Truth**: Chinese rule specifications under "
        "[`handbook/rules/`](../handbook/rules/) "
        "(see [handbook/README.md](../handbook/README.md))",
        "- **Structured Dictionary**: [`generated/rules.json`](./rules.json)",
        f"- **Implemented Rules**: {len(rules)}",
        "",
        "## Rule Index",
        "",
        "| Rule ID | Level | Chapter | Python Scope | Coverage | Human Review | "
        "Tool Mappings | Summary |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]

    for rule in rules:
        if rule.tools:
            tool_desc = ", ".join(
                f"{t.tool} ({', '.join(t.codes)}; {t.config_status})"
                for t in rule.tools
            )
        else:
            tool_desc = "None (behavioral tests + review)"
        human_flag = "Required" if rule.requires_human_review else "Optional"
        rel_link = f"../{rule.source_path}"
        lines.append(
            f"| [{rule.rule_id}]({rel_link}) | {LEVEL_EN[rule.level]} | "
            f"Ch. {rule.chapter_number} | `{rule.python_scope}` | "
            f"`{rule.coverage}` | {human_flag} | {tool_desc} | {rule.summary_en} |"
        )

    lines.append("")
    lines.append("## Rule Details")

    for rule in rules:
        rel_link = f"../{rule.source_path}"
        lines.extend(
            [
                "",
                f"### {rule.rule_id} — {rule.title_en}",
                "",
                f"- **Chinese Source**: [{rule.rule_id} ({rule.title_zh})]({rel_link})",
                f"- **Constraint Level**: {LEVEL_EN[rule.level]} (`【{rule.level_zh}】`)",
                f"- **Chapter**: {rule.chapter_en}",
                f"- **Python Scope**: `{rule.python_scope}` "
                f"(min `{rule.min_python}`, target max `{rule.max_target_python}`)",
                f"- **Applicability**: {rule.applicability_en}",
                f"- **Automation Coverage**: `{rule.coverage}` "
                f"(human review required: `{rule.requires_human_review}`)",
                f"- **Source review date**: `{rule.verified_date}`",
                "",
                f"**Summary**: {rule.summary_en}",
                "",
                "**Tool Mappings**:",
            ]
        )
        if rule.tools:
            for tool in rule.tools:
                codes_str = ", ".join(f"`{code}`" for code in tool.codes)
                lines.append(
                    f"- `{tool.tool}` ({codes_str}, status=`{tool.config_status}`): "
                    f"{tool.scope_note_en}"
                )
        else:
            lines.append(
                "- None configured as a complete automated gate; enforced via "
                "runtime validation code, automated boundary tests, and code review."
            )

        lines.append("")
        lines.append("**Not Covered by Static Tools**:")
        for gap in rule.not_covered_en:
            lines.append(f"- {gap}")

        lines.append("")
        lines.append("**Executable Examples & Tests**:")
        for ex in rule.compliant_examples:
            lines.append(
                f"- Compliant: [`{ex.path}`](../{ex.path}) (`{ex.symbol}`) — "
                f"{ex.description_en}"
            )
        for ex in rule.violation_examples:
            lines.append(
                f"- Violation / Counterexample: [`{ex.path}`](../{ex.path}) "
                f"(`{ex.symbol}`) — {ex.description_en}"
            )
        for test_ref in rule.behavior_tests:
            lines.append(
                f"- Test: [`{test_ref.path}`](../{test_ref.path}) (`{test_ref.symbol}`)"
            )

        lines.append("")
        lines.append("**Authoritative Sources & Engineering Decisions**:")
        for src in rule.sources:
            if src.url is not None:
                lines.append(
                    f"- [{src.title}]({src.url}) (`{src.kind}`, verified `{src.verified_date}`)"
                )
            elif src.ref is not None:
                lines.append(
                    f"- [{src.title}](../{src.ref}) (`{src.kind}`, verified `{src.verified_date}`)"
                )

    return "\n".join(lines) + "\n"


def _portable_clause(text: str) -> str:
    """Keep the source wording and labels without links outside the skill."""
    return re.sub(r"\[([^\]]+)\]\(\.{1,2}/[^)]+\)", r"\1", text)


def render_agent_routing_md(rules: Sequence[RuleSpec], version: str) -> str:
    """Render a manual routing fallback for clients without script execution.

    Trigger terms remain in the structured catalog and rule metadata so this
    human-readable card does not duplicate the largest routing field for every
    rule.  The deterministic router consumes those terms directly.
    """
    lines: list[str] = [
        "# AI Agent Routing Cards",
        "",
        "<!-- Generated automatically by `python -m tools.generate`. "
        "Do not edit manually. -->",
        "",
        f"- **Handbook version** `{version}`",
        "Use this card when `route.py` is unavailable or execution is prohibited.",
        "- **Merge order**: baseline rules, matched profile focus rules, then trigger-term matches.",
        "- **Priority order**: P1, P2, P3, then stable rule ID order.",
        "Trigger hints omit ID, title and chapter aliases. See `generated/agent-routing.json` for all terms.",
        "",
        "When clauses are needed, use `rule.py` with matching sources if permitted. "
        "Otherwise read the exact ID in its topic slice or Chinese source. "
        "For high-risk tasks check all `[agent]` fields in the source.",
        "",
        "| Rule ID | P | Topic | Trigger hints | Preflight | Evidence | Stop | Human decision |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]

    def compact(items: tuple[str, ...]) -> str:
        """Keep one actionable hint here; full lists remain in the rule source."""
        if not items:
            return "—"
        return items[0].replace("|", "／") + (
            "（其余见规则元数据）" if len(items) > 1 else ""
        )

    for rule in sorted(rules, key=lambda item: (item.agent.priority, item.rule_id)):
        aliases = {rule.rule_id, rule.title_zh, rule.chapter_zh}
        trigger_hints = "、".join(
            term for term in rule.agent.trigger_terms if term not in aliases
        ).replace("|", "／")

        lines.append(
            f"| `{rule.rule_id}` | `P{rule.agent.priority}` | "
            f"`{_slice_name_for_chapter(rule.chapter_number)}` | "
            f"{trigger_hints} | "
            f"{compact(rule.agent.preflight_zh)} | "
            f"{compact(rule.agent.required_evidence_zh)} | "
            f"{compact(rule.agent.stop_conditions_zh)} | "
            f"{compact(rule.agent.human_decision_zh)} |"
        )
    return "\n".join(lines) + "\n"


def _slice_name_for_chapter(chapter_number: int) -> str:
    """Return the generated topic slice containing a chapter."""
    for filename, _, start, end in SKILL_REF_SLICES:
        if start <= chapter_number <= end:
            return filename
    raise ValueError(f"No Skill reference slice contains chapter {chapter_number}")


def render_skill_slice_md(
    rules: Sequence[RuleSpec],
    *,
    version: str,
    title: str,
    chapter_start: int,
    chapter_end: int,
) -> str:
    """Render a standalone-portable Agent Skill reference slice (no repo-escaping links)."""
    selected = sorted(
        (r for r in rules if chapter_start <= r.chapter_number <= chapter_end),
        key=lambda r: (r.chapter_number, r.rule_id),
    )
    lines: list[str] = [
        f"# {title}",
        "",
        "<!-- Generated automatically by `python -m tools.generate`. "
        "Do not edit manually. -->",
        "",
        f"- **Handbook version** `{version}`",
        "- **Source of Truth**: `handbook/rules/*.md` in *Modern Python Guidelines (Lingxiao Edition)*",
        f"- **Chapter Range**: Ch. {chapter_start}–{chapter_end}",
        f"- **Rules in Slice**: {len(selected)}",
        "- **Back to Entry**: [SKILL.md](../SKILL.md) · [Full Rule & Chapter Index](./04-rule-index-and-chapters.md)",
        "",
        "## Quick Summary Table",
        "",
        "| Rule ID | Priority | Level | Chapter | Python Scope | Coverage | Summary |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for rule in selected:
        lines.append(
            f"| `{rule.rule_id}` | P{rule.agent.priority} | "
            f"{LEVEL_EN[rule.level]} (`【{rule.level_zh}】`) | "
            f"Ch. {rule.chapter_number} | `{rule.python_scope}` | `{rule.coverage}` | "
            f"{rule.summary_en} |"
        )

    lines.append("")
    lines.append("## Detailed Guardrails")
    for rule in selected:
        lines.extend(
            [
                "",
                f"### {rule.rule_id}: {rule.title_zh}",
                "",
                f"- **English Title**: {rule.title_en}",
                f"- **Level**: {LEVEL_EN[rule.level]} (`【{rule.level_zh}】`) | **Chapter**: {rule.chapter_zh}",
                f"- **Scope**: `{rule.python_scope}` | **Applicability**: {rule.applicability_zh}",
                f"- **Coverage**: `{rule.coverage}` | **Human Review Required**: `{rule.requires_human_review}`",
                f"- **AI Priority**: `P{rule.agent.priority}` | **Routing card**: "
                f"[05-agent-routing.md](./{AGENT_ROUTING_REFERENCE})",
                "",
                f"**Rule Summary**: {rule.summary_en}",
                "",
            ]
        )
        lines.extend(
            [
                "",
                f"**正式条款** (`{rule.source_path}`)",
                "",
                _portable_clause(rule.requirement_zh),
                "",
                "**适用边界与例外**",
                "",
                _portable_clause(rule.exceptions_zh),
                "",
                "**Tool Support**:",
            ]
        )
        if rule.tools:
            for tool in rule.tools:
                codes = ", ".join(f"`{c}`" for c in tool.codes)
                lines.append(
                    f"- `{tool.tool}` ({codes}, `{tool.config_status}`): {tool.scope_note_en}"
                )
        else:
            lines.append(
                "- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review."
            )
        lines.append("")
        lines.append("**Blind Spots (Must Check Manually / In Tests)**:")
        for gap in rule.not_covered_en:
            lines.append(f"- {gap}")
        lines.append("")
        lines.append("**Canonical Examples & Tests (Reference Paths)**:")
        for ex in rule.compliant_examples:
            lines.append(f"- Compliant: `{ex.path}#{ex.symbol}` — {ex.description_en}")
        for ex in rule.violation_examples:
            lines.append(
                f"- Counterexample / Violation: `{ex.path}#{ex.symbol}` — {ex.description_en}"
            )
        for t in rule.behavior_tests:
            lines.append(f"- Test: `{t.path}#{t.symbol}`")

    return "\n".join(lines) + "\n"


def render_skill_index_md(rules: Sequence[RuleSpec], version: str) -> str:
    """Render standalone-portable full rule index and 24-chapter map for the Agent Skill."""
    rules_by_chapter: dict[int, list[RuleSpec]] = {}
    level_counts: dict[str, int] = {"mandatory": 0, "recommended": 0, "reference": 0}
    for rule in rules:
        rules_by_chapter.setdefault(rule.chapter_number, []).append(rule)
        level_counts[rule.level] = level_counts.get(rule.level, 0) + 1

    slice_by_chapter: dict[int, str] = {}
    for filename, _, start_ch, end_ch in SKILL_REF_SLICES:
        for ch in range(start_ch, end_ch + 1):
            slice_by_chapter[ch] = filename

    lines: list[str] = [
        "# Rule Index & 24-Chapter Map",
        "",
        "<!-- Generated automatically by `python -m tools.generate`. "
        "Do not edit manually. -->",
        "",
        "- **Back to Entry**: [SKILL.md](../SKILL.md)",
        f"- **Total Formal Rules**: {len(rules)} "
        f"(Mandatory: {level_counts['mandatory']}, "
        f"Recommended: {level_counts['recommended']}, "
        f"Reference: {level_counts['reference']})",
        f"- **Handbook version** `{version}` | **License**: `Apache-2.0`",
        "",
        "## 24-Chapter Coverage Map",
        "",
        "| Chapter | Chinese Title | English Title | Reference Slice | Linked Formal Rules |",
        "| --- | --- | --- | --- | --- |",
    ]
    for ch_num in sorted(CHAPTER_CATALOG):
        zh_title, en_title = CHAPTER_CATALOG[ch_num]
        slice_file = slice_by_chapter[ch_num]
        ch_rules = sorted(
            rules_by_chapter.get(ch_num, ()), key=lambda item: item.rule_id
        )
        rule_str = ", ".join(f"`{r.rule_id}`" for r in ch_rules) if ch_rules else "—"
        lines.append(
            f"| Ch. {ch_num:02d} | {zh_title} | {en_title} | "
            f"[{slice_file}](./{slice_file}) | {rule_str} |"
        )

    lines.extend(
        [
            "",
            "## Complete Formal Rule Directory",
            "",
            "| Rule ID | Priority | Level | Chapter | Scope | Coverage | Tool Mappings | Chinese Title |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for rule in rules:
        tool_str = (
            ", ".join(
                f"`{t.tool}` ({'/'.join(t.codes)}; {t.config_status})"
                for t in rule.tools
            )
            if rule.tools
            else "behavioral tests + review"
        )
        slice_file = slice_by_chapter[rule.chapter_number]
        lines.append(
            f"| [`{rule.rule_id}`](./{slice_file}) | P{rule.agent.priority} | "
            f"{LEVEL_EN[rule.level]} (`【{rule.level_zh}】`) | "
            f"Ch. {rule.chapter_number} | `{rule.python_scope}` | `{rule.coverage}` | "
            f"{tool_str} | {rule.title_zh} |"
        )

    return "\n".join(lines) + "\n"


def _readme_index(path: Path, rules: Sequence[RuleSpec]) -> str:
    """Regenerate only marked table bodies. Preserve introductions and headings."""
    handbook = path.parent.name == "handbook"
    english = path.name == "README_EN.md"
    rows = []
    for rule in rules:
        link = f"./rules/{rule.rule_id}.md" if handbook else f"./{rule.source_path}"
        level = LEVEL_EN[rule.level] if english else f"【{rule.level_zh}】"
        chapter = (
            rule.chapter_zh
            if handbook
            else (
                f"Ch. {rule.chapter_number}"
                if english
                else f"第{rule.chapter_number}章"
            )
        )
        title = rule.title_en if english else rule.title_zh
        tools = []
        for mapping in rule.tools:
            codes = ", ".join(f"`{code}`" for code in mapping.codes)
            status = (
                f" ({mapping.config_status})"
                if english
                else f"（{mapping.config_status}）"
            )
            tools.append(f"{mapping.tool} {codes}{status}")
        boundary = " + ".join(
            tools + ["behavioral tests + review" if english else "行为测试 + 人工评审"]
        )
        if not tools and english:
            boundary = "Behavioral tests + review"
        rows.append(
            f"| [{rule.rule_id}]({link}) | {level} | {chapter} | {rule.python_scope} | {title} | {boundary} |"
        )
    tables = {"rules": rows}
    if handbook:
        chapters = []
        for num, (title, _) in CHAPTER_CATALOG.items():
            links = [
                f"[{r.rule_id}](./rules/{r.rule_id}.md)"
                for r in rules
                if r.chapter_number == num
            ]
            route = Path(CHAPTER_FILES[num]).name
            chapters.append(
                f"| 第{num}章 | [{title.split(' ', 1)[1]}](./chapters/{route}) | {'、'.join(links) or '—'} | 正式规则 {len(links)} 条 |"
            )
        tables["chapters"] = chapters
    text = path.read_text(encoding="utf-8")
    for name, body in tables.items():
        marker = f"<!-- derived: {name} -->"
        pattern = rf"(?m)^({marker}\n\| [^\n]+\n\| --- [^\n]+\n)(?:\| [^\n]*\n)*(?=<!-- /derived -->$)"
        matches = list(re.finditer(pattern, text))
        if len(matches) != 1:
            raise RuleValidationError(f"{path.name}: expected one marked {name} table")
        match = matches[0]
        text = text[: match.end(1)] + "\n".join(body) + "\n" + text[match.end() :]
    return text


def expected_derived_outputs(
    repo_root: Path,
    rules: Sequence[RuleSpec],
) -> dict[Path, str]:
    """Build deterministic map of all derived files generated from SSOT."""
    skill_ref_dir = repo_root / "skills" / "modern-python-guidelines" / "references"
    version = read_handbook_version(repo_root)
    skill = skill_ref_dir.parent / "SKILL.md"
    outputs: dict[Path, str] = {
        repo_root / "generated" / "rules.json": render_rules_json(rules, version),
        repo_root / "generated" / "agent-routing.json": render_agent_routing_json(
            rules, version
        ),
        repo_root / "generated" / "rules.en.md": render_rules_en_md(rules, version),
        skill: render_version_line(
            skill.read_text(encoding="utf-8"), version, skill.name
        ),
        skill_ref_dir / "04-rule-index-and-chapters.md": render_skill_index_md(
            rules, version
        ),
        skill_ref_dir / AGENT_ROUTING_REFERENCE: render_agent_routing_md(
            rules, version
        ),
    }
    for filename, title, start_ch, end_ch in SKILL_REF_SLICES:
        outputs[skill_ref_dir / filename] = render_skill_slice_md(
            rules,
            version=version,
            title=title,
            chapter_start=start_ch,
            chapter_end=end_ch,
        )
    for name in ("README.md", "README_EN.md", "handbook/README.md"):
        path = repo_root / name
        outputs[path] = render_version_line(_readme_index(path, rules), version, name)
    return outputs


def generate_artifacts(repo_root: Path, *, check: bool = False) -> list[str]:
    """Generate or check rule artifacts, Skill files, README tables and version lines.

    Returns a list of error messages (empty on success).
    """
    try:
        rules = load_all_rules(repo_root)
        expected_outputs = expected_derived_outputs(repo_root, rules)
    except (RuleValidationError, ValueError, OSError) as exc:
        return [str(exc)]

    skill_ref_dir = repo_root / "skills" / "modern-python-guidelines" / "references"
    expected_ref_names = {p.name for p in expected_outputs if p.parent == skill_ref_dir}

    if not check:
        for dest, content in expected_outputs.items():
            if not dest.exists() or dest.read_bytes() != content.encode("utf-8"):
                write_utf8_lf(dest, content)
        if skill_ref_dir.is_dir():
            for existing in sorted(skill_ref_dir.glob("*.md")):
                if existing.name not in expected_ref_names:
                    existing.unlink()
        return []

    errors: list[str] = []
    for dest, expected_content in expected_outputs.items():
        rel = dest.relative_to(repo_root).as_posix()
        if not dest.is_file():
            errors.append(
                f"[Drift] Missing generated file: {rel} "
                "(run `python -m tools.generate`)"
            )
            continue
        actual_bytes = dest.read_bytes()
        expected_bytes = expected_content.encode("utf-8")
        if actual_bytes != expected_bytes:
            errors.append(
                f"[Drift] Generated file out of sync: {rel} "
                "(run `python -m tools.generate`)"
            )
    if skill_ref_dir.is_dir():
        for existing in sorted(skill_ref_dir.glob("*.md")):
            if existing.name not in expected_ref_names:
                rel = existing.relative_to(repo_root).as_posix()
                errors.append(
                    f"[Drift] Unexpected stale generated file: {rel} "
                    "(run `python -m tools.generate`)"
                )
    return errors


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.generate",
        description=(
            "Generate or check the rule catalog, Skill and marked README fields."
        ),
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help=("Read-only check against handbook/rules/*.md and HANDBOOK_VERSION."),
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=REPO_ROOT,
        help="Repository root directory (defaults to this project root).",
    )
    args = parser.parse_args(argv)

    errors = generate_artifacts(args.root.resolve(), check=args.check)
    if errors:
        for err in errors:
            safe_write_line(f"ERROR: {err}", stream=sys.stderr)
        return 1

    if args.check:
        safe_write_line(
            "OK: generated/rules.json, generated/rules.en.md, "
            "Skill, README tables and handbook versions are up to date."
        )
    else:
        safe_write_line(
            "Generated generated/rules.json, generated/rules.en.md, "
            "Skill references, README tables and handbook versions."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
