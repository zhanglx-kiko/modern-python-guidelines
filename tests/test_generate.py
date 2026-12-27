"""Regression tests for tools.generate and tools._rules (SSOT, P1-04, P2-03)."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from tools._common import REPO_ROOT
from tools._docs_check import _verify_handbook_navigation_and_chapters
from tools._rules import load_all_rules
from tools.generate import generate_artifacts


def _copy_project_subset(dest: Path) -> Path:
    """Copy rule sources, referenced code/tests, tools, generated, and skill artifacts to tmp."""
    for rel_dir in (
        "handbook",
        "examples",
        "fixtures",
        "tests",
        "tools",
        "generated",
        "skills",
    ):
        src = REPO_ROOT / rel_dir
        if src.exists():
            shutil.copytree(src, dest / rel_dir)
    for rel_file in (
        "LICENSE",
        "pyproject.toml",
        "README.md",
        "README_EN.md",
        "HANDBOOK_VERSION",
    ):
        src_file = REPO_ROOT / rel_file
        if src_file.exists():
            shutil.copy2(src_file, dest / rel_file)
    return dest


def _write_lf(path: Path, text: str) -> None:
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def test_consecutive_generation_is_byte_identical(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")

    assert generate_artifacts(root, check=False) == []
    ref_dir = root / "skills" / "modern-python-guidelines" / "references"
    first_json = (root / "generated" / "rules.json").read_bytes()
    first_routing = (root / "generated" / "agent-routing.json").read_bytes()
    first_en = (root / "generated" / "rules.en.md").read_bytes()
    first_refs = {p.name: p.read_bytes() for p in sorted(ref_dir.glob("*.md"))}
    assert len(first_refs) == 5

    assert generate_artifacts(root, check=False) == []
    second_json = (root / "generated" / "rules.json").read_bytes()
    second_routing = (root / "generated" / "agent-routing.json").read_bytes()
    second_en = (root / "generated" / "rules.en.md").read_bytes()
    second_refs = {p.name: p.read_bytes() for p in sorted(ref_dir.glob("*.md"))}

    assert first_json == second_json
    assert first_routing == second_routing
    assert first_en == second_en
    assert first_refs == second_refs
    for raw in (first_json, first_routing, first_en, *first_refs.values()):
        assert b"\r" not in raw
        assert not raw.startswith(b"\xef\xbb\xbf")
    assert generate_artifacts(root, check=True) == []


def test_skill_reference_drift_and_stale_file_detected_read_only(
    tmp_path: Path,
) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    assert generate_artifacts(root, check=False) == []

    ref_dir = root / "skills" / "modern-python-guidelines" / "references"
    target = ref_dir / "04-rule-index-and-chapters.md"
    drifted = target.read_text(encoding="utf-8") + "\n<!-- manual edit -->\n"
    _write_lf(target, drifted)

    errors = generate_artifacts(root, check=True)
    assert any("04-rule-index-and-chapters.md" in err for err in errors)
    assert target.read_text(encoding="utf-8") == drifted

    assert generate_artifacts(root, check=False) == []
    stale = ref_dir / "99-stale-manual.md"
    _write_lf(stale, "# stale\n")
    stale_errors = generate_artifacts(root, check=True)
    assert any("99-stale-manual.md" in err for err in stale_errors)
    assert stale.is_file()


def test_duplicate_rule_id_is_rejected(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    orig = root / "handbook" / "rules" / "PY-FUN-001.md"
    dup = root / "handbook" / "rules" / "PY-FUN-999.md"
    dup.write_bytes(orig.read_bytes())

    errors = generate_artifacts(root, check=True)
    assert any("Duplicate rule ID" in err for err in errors)


def test_invalid_level_is_rejected(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    rule = root / "handbook" / "rules" / "PY-FUN-001.md"
    _write_lf(
        rule,
        rule.read_text(encoding="utf-8").replace(
            'level = "mandatory"', 'level = "critical"', 1
        ),
    )

    errors = generate_artifacts(root, check=True)
    assert any("invalid level" in err for err in errors)


def test_missing_required_field_is_rejected(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    rule = root / "handbook" / "rules" / "PY-TYP-001.md"
    lines = [
        line
        for line in rule.read_text(encoding="utf-8").splitlines()
        if not line.startswith("summary_en = ")
    ]
    _write_lf(rule, "\n".join(lines) + "\n")

    errors = generate_artifacts(root, check=True)
    assert any("summary_en" in err for err in errors)


def test_agent_routing_contract_is_present_in_catalog(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    assert generate_artifacts(root, check=False) == []
    payload = json.loads(
        (root / "generated" / "rules.json").read_text(encoding="utf-8")
    )
    assert payload["rules"]
    for rule in payload["rules"]:
        routing = rule["agent"]
        assert routing["priority"] in {1, 2, 3}
        assert rule["id"] in routing["trigger_terms"]
        assert routing["preflight_zh"]
        assert routing["required_evidence_zh"]
        assert routing["stop_conditions_zh"]
        assert routing["human_decision_zh"]


def test_skill_has_compact_fallback_routing_card(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    assert generate_artifacts(root, check=False) == []
    refs = root / "skills/modern-python-guidelines/references"
    routing = refs / "05-agent-routing.md"
    text = routing.read_text(encoding="utf-8")
    assert "AI Agent Routing Cards" in text
    assert "route.py" in text and "rule.py" in text
    assert "execution is prohibited" in text
    assert "load only the matching topic slice" not in text
    assert "| Rule ID | P | Topic | Trigger hints |" in text
    assert "PY-FUN-001" in text
    assert "**Preflight**" not in text
    for name in (
        "01-foundations-types-exceptions.md",
        "02-resources-time-concurrency-db.md",
        "03-architecture-security-web-ai.md",
    ):
        slice_text = (refs / name).read_text(encoding="utf-8")
        assert "AI Routing Contract" not in slice_text
        assert "**Routing card**" in slice_text
    assert generate_artifacts(root, check=True) == []


def test_agent_priority_must_match_constraint_level(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    rule = root / "handbook" / "rules" / "PY-TYP-001.md"
    text = rule.read_text(encoding="utf-8").replace("priority = 1", "priority = 3", 1)
    _write_lf(rule, text)
    errors = generate_artifacts(root, check=True)
    assert any(
        "agent.priority 3 does not match level 'mandatory'" in err for err in errors
    )


def test_missing_code_reference_is_rejected(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    rule = root / "handbook" / "rules" / "PY-VAL-001.md"
    _write_lf(
        rule,
        rule.read_text(encoding="utf-8").replace(
            'symbol = "validate_boxes"', 'symbol = "non_existent_validator"', 1
        ),
    )

    errors = generate_artifacts(root, check=True)
    assert any("non_existent_validator" in err for err in errors)


def test_min_greater_than_max_python_version_is_rejected(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    rule = root / "handbook" / "rules" / "PY-FUN-001.md"
    _write_lf(
        rule,
        rule.read_text(encoding="utf-8").replace(
            'min_python = "3.11"', 'min_python = "3.16"', 1
        ),
    )

    errors = generate_artifacts(root, check=True)
    assert any(
        "min_python (3.16) must be <= max_target_python (3.15)" in e for e in errors
    )


def test_chapter_number_and_title_mismatch_is_rejected(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    rule = root / "handbook" / "rules" / "PY-FUN-001.md"
    _write_lf(
        rule,
        rule.read_text(encoding="utf-8").replace(
            "chapter_number = 5", "chapter_number = 8", 1
        ),
    )

    errors = generate_artifacts(root, check=True)
    assert any("does not match chapter 8 canonical title" in err for err in errors)


def test_invalid_calendar_date_is_rejected(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    rule = root / "handbook" / "rules" / "PY-FUN-001.md"
    _write_lf(
        rule,
        rule.read_text(encoding="utf-8").replace(
            'verified_date = "2026-12-15"', 'verified_date = "2026-02-30"', 1
        ),
    )

    errors = generate_artifacts(root, check=True)
    assert any("not a valid calendar date" in err for err in errors)


def test_tests_referencing_business_function_is_rejected(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    rule = root / "handbook" / "rules" / "PY-TYP-001.md"
    _write_lf(
        rule,
        rule.read_text(encoding="utf-8").replace(
            'path = "tests/test_rule_py_typ_001.py"\nsymbol = "test_compliant_calculate_units_accepts_int"',
            'path = "examples/replenishment/importer.py"\nsymbol = "calculate_units"',
            1,
        ),
    )

    errors = generate_artifacts(root, check=True)
    assert any("must reside under one of ('tests/',)" in err for err in errors)


def test_deleting_sync_code_marker_and_modifying_code_is_rejected(
    tmp_path: Path,
) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    rule = root / "handbook" / "rules" / "PY-FUN-001.md"
    _write_lf(
        rule,
        rule.read_text(encoding="utf-8")
        .replace(
            "<!-- sync-code: fixtures/violations/mutable_default.py#collect_boxes_violation -->\n",
            "",
            1,
        )
        .replace(
            "    items.append(quantity)\n    return items",
            "    items.append(quantity + 99)\n    return items",
            1,
        ),
    )

    errors = generate_artifacts(root, check=True)
    assert any("unmarked ```python block" in err for err in errors)


def test_p2_03_unauthorized_fences_and_complete_fn_illustrative_snippet_rejected(
    tmp_path: Path,
) -> None:
    """P2-03: Reject ```py, unlabeled/tilde fences, and any def/class in illustrative-snippet."""
    # 1. Unmarked ```py fence with a sneaky violation inside ## 合规正例
    root_py = _copy_project_subset(tmp_path / "py_fence")
    r_py = root_py / "handbook" / "rules" / "PY-FUN-001.md"
    _write_lf(
        r_py,
        r_py.read_text(encoding="utf-8").replace(
            "\n## 适用边界与例外",
            "\n```py\ndef sneaky(items: list[int] = []) -> list[int]:\n    return items\n```\n\n## 适用边界与例外",
            1,
        ),
    )
    errs_py = generate_artifacts(root_py, check=True)
    assert any("unauthorized or unlabeled code fence" in e for e in errs_py)

    # 2. Unlabeled ``` fence and ~~~python tilde fence
    root_bare = _copy_project_subset(tmp_path / "bare_fence")
    r_bare = root_bare / "handbook" / "rules" / "PY-FUN-001.md"
    _write_lf(
        r_bare,
        r_bare.read_text(encoding="utf-8").replace(
            "\n## 适用边界与例外",
            "\n```\nx = []\n```\n\n## 适用边界与例外",
            1,
        ),
    )
    assert any(
        "unauthorized or unlabeled code fence" in e
        for e in generate_artifacts(root_bare, check=True)
    )

    root_tilde = _copy_project_subset(tmp_path / "tilde_fence")
    r_tilde = root_tilde / "handbook" / "rules" / "PY-FUN-001.md"
    _write_lf(
        r_tilde,
        r_tilde.read_text(encoding="utf-8").replace(
            "\n## 适用边界与例外",
            "\n~~~python\nx = []\n~~~\n\n## 适用边界与例外",
            1,
        ),
    )
    assert any(
        "tilde code fence" in e for e in generate_artifacts(root_tilde, check=True)
    )

    # 3. illustrative-snippet containing a brand-new complete function (different name!)
    root_newfn = _copy_project_subset(tmp_path / "illus_new_fn")
    r_newfn = root_newfn / "handbook" / "rules" / "PY-FUN-001.md"
    _write_lf(
        r_newfn,
        r_newfn.read_text(encoding="utf-8").replace(
            "\n## 适用边界与例外",
            "\n<!-- illustrative-snippet: trying to smuggle a complete function -->\n"
            "```python\ndef completely_new_name(items: list[int] = []) -> list[int]:\n"
            "    items.append(1)\n    return items\n```\n\n## 适用边界与例外",
            1,
        ),
    )
    errs_newfn = generate_artifacts(root_newfn, check=True)
    assert any(
        "must not contain complete FunctionDef definition" in e for e in errs_newfn
    )

    # 4. illustrative-snippet containing a class definition is also rejected
    root_cls = _copy_project_subset(tmp_path / "illus_cls")
    r_cls = root_cls / "handbook" / "rules" / "PY-FUN-001.md"
    _write_lf(
        r_cls,
        r_cls.read_text(encoding="utf-8").replace(
            "\n## 适用边界与例外",
            "\n<!-- illustrative-snippet: trying to smuggle a class -->\n"
            "```python\nclass SneakyContainer:\n    pass\n```\n\n## 适用边界与例外",
            1,
        ),
    )
    errs_cls = generate_artifacts(root_cls, check=True)
    assert any("must not contain complete ClassDef definition" in e for e in errs_cls)

    # 5. Legitimate incomplete expression fragment under illustrative-snippet is ALLOWED
    root_frag = _copy_project_subset(tmp_path / "illus_fragment")
    r_frag = root_frag / "handbook" / "rules" / "PY-FUN-001.md"
    _write_lf(
        r_frag,
        r_frag.read_text(encoding="utf-8").replace(
            "\n## 适用边界与例外",
            "\n<!-- illustrative-snippet: incomplete one-line call expression only -->\n"
            "```python\nbatch = collect_box_quantities(3)\n```\n\n## 适用边界与例外",
            1,
        ),
    )
    assert generate_artifacts(root_frag, check=True) == []


def test_b006_wrong_diagnostic_location_is_rejected_at_generation(
    tmp_path: Path,
) -> None:
    """P1-04: Tool/code/location mismatch (B006 with def_header) fails rule validation."""
    root = _copy_project_subset(tmp_path / "b006_loc")
    rule = root / "handbook" / "rules" / "PY-FUN-001.md"
    _write_lf(
        rule,
        rule.read_text(encoding="utf-8").replace(
            'diagnostic_location = "default_value"',
            'diagnostic_location = "def_header"',
            1,
        ),
    )
    errors = generate_artifacts(root, check=True)
    assert any("requires diagnostic_location in ['default_value']" in e for e in errors)


def test_metadata_prose_sync_mismatch_is_rejected(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    rule = root / "handbook" / "rules" / "PY-TYP-001.md"
    _write_lf(
        rule,
        rule.read_text(encoding="utf-8").replace(
            "<!-- sync-code: examples/replenishment/importer.py#calculate_units -->",
            "<!-- sync-code: examples/replenishment/importer.py#validate_sku -->",
            1,
        ),
    )

    errors = generate_artifacts(root, check=True)
    assert errors


def test_synced_code_block_mismatch_is_rejected(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    rule = root / "handbook" / "rules" / "PY-FUN-001.md"
    _write_lf(
        rule,
        rule.read_text(encoding="utf-8").replace(
            "    items.append(quantity)\n    return items",
            "    items.append(quantity + 1)\n    return items",
            1,
        ),
    )

    errors = generate_artifacts(root, check=True)
    assert any("does not match source file verbatim" in err for err in errors)


def test_path_escaping_repo_root_is_rejected(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    rule = root / "handbook" / "rules" / "PY-VAL-001.md"
    _write_lf(
        rule,
        rule.read_text(encoding="utf-8").replace(
            'ref = "examples/replenishment/importer.py"',
            'ref = "../outside.py"',
            1,
        ),
    )

    errors = generate_artifacts(root, check=True)
    assert any("must not escape repository root" in err for err in errors)


def test_english_artifact_drift_detected_and_check_is_read_only(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    assert generate_artifacts(root, check=False) == []

    en_path = root / "generated" / "rules.en.md"
    drifted_content = en_path.read_text(encoding="utf-8") + "\n<!-- manual edit -->\n"
    _write_lf(en_path, drifted_content)

    errors = generate_artifacts(root, check=True)
    assert any("generated/rules.en.md" in err for err in errors)
    assert en_path.read_text(encoding="utf-8") == drifted_content


def test_json_artifact_drift_detected_and_check_is_read_only(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    assert generate_artifacts(root, check=False) == []

    json_path = root / "generated" / "rules.json"
    original_text = json_path.read_text(encoding="utf-8")
    drifted_content, count = re.subn(
        r'"rule_count": \d+', '"rule_count": 999', original_text, count=1
    )
    assert count == 1 and drifted_content != original_text
    _write_lf(json_path, drifted_content)

    errors = generate_artifacts(root, check=True)
    assert any("generated/rules.json" in err for err in errors)
    assert json_path.read_text(encoding="utf-8") == drifted_content


def test_chapter_evidence_requires_exact_rule_paths_and_test(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    rules = load_all_rules(root)
    chapter = next((root / "handbook/chapters").glob("07-*.md"))
    text = chapter.read_text(encoding="utf-8")
    row = next(line for line in text.splitlines() if line.startswith("> **实测依据**"))
    for original, wrong in (
        ("api_and_modules.py", "time_and_money.py"),
        ("extract_positive_box_count", "extract_sku_from_unknown_payload"),
        (
            "test_py_typ_002_object_narrowing_rejects_bool_and_non_mappings",
            "test_py_mod_002_explicit_all_exports_boundary",
        ),
        ("PY-TYP-002", "PY-OBJ-002"),
    ):
        assert original in row
        broken = text.replace(row, row.replace(original, wrong))
        _write_lf(chapter, broken)
        errors = _verify_handbook_navigation_and_chapters(root, rules)
        assert any("evidence" in error for error in errors)
        assert chapter.read_text(encoding="utf-8") == broken
    _write_lf(
        chapter, text + "\n教学片段中的 `local_example()` 和 `asyncio.gather`。\n"
    )
    assert _verify_handbook_navigation_and_chapters(root, rules) == []


def test_rule_add_remove_updates_indexes_and_rejects_stale_rows(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "repo")
    source = root / "handbook/rules/PY-AGT-001.md"
    original = source.read_bytes()
    baseline = len(load_all_rules(root))
    tables = [
        root / name for name in ("README.md", "README_EN.md", "handbook/README.md")
    ]
    reference = (
        root
        / "skills/modern-python-guidelines/references/04-rule-index-and-chapters.md"
    )
    english = root / "generated/rules.en.md"
    catalog = root / "generated/rules.json"
    routing = root / "generated" / "agent-routing.json"
    outputs = [*tables, reference, english, catalog, routing]
    saved = {p: p.read_bytes() for p in outputs}
    # Keep the surrounding handbook links consistent in the reduced copy.
    chapter = next((root / "handbook/chapters").glob("24-*.md"))
    chapter_text = chapter.read_text(encoding="utf-8")
    _write_lf(
        chapter,
        "\n".join(
            line for line in chapter_text.splitlines() if "PY-AGT-001" not in line
        )
        + "\n",
    )
    source.unlink()
    errors = generate_artifacts(root, check=True)
    assert all(
        any(p.relative_to(root).as_posix() in e for e in errors) for p in outputs
    )
    assert {p: p.read_bytes() for p in outputs} == saved
    assert generate_artifacts(root) == []
    assert generate_artifacts(root, check=True) == []
    assert all(b"PY-AGT-001" not in p.read_bytes() for p in outputs)
    assert json.loads(catalog.read_bytes())["rule_count"] == baseline - 1
    assert f"**Implemented Rules**: {baseline - 1}\n" in english.read_text(
        encoding="utf-8"
    )
    status = next(
        line
        for line in english.read_text(encoding="utf-8").splitlines()
        if line.startswith("- **Status**")
    )
    assert f"{baseline} " not in status
    assert f"**Total Formal Rules**: {baseline - 1} " in reference.read_text(
        encoding="utf-8"
    )
    assert _verify_handbook_navigation_and_chapters(root, load_all_rules(root)) == []
    source.write_bytes(original)
    _write_lf(chapter, chapter_text)
    assert generate_artifacts(root, check=True)
    assert generate_artifacts(root) == []
    assert {p: p.read_bytes() for p in outputs} == saved
    assert generate_artifacts(root, check=True) == []


def test_standalone_skill_tracks_changes_to_exceptions(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "book")
    rule = root / "handbook/rules/PY-NET-001.md"
    clause = "仅用于隔离测试的重放边界"
    title = "## 适用边界与例外"
    _write_lf(
        rule, rule.read_text(encoding="utf-8").replace(title, f"{title}\n\n{clause}")
    )
    reference = "02-resources-time-concurrency-db.md"
    assert any(reference in err for err in generate_artifacts(root, check=True))
    assert generate_artifacts(root, check=False) == []
    copied = (
        root / "skills/modern-python-guidelines/references" / reference
    ).read_text(encoding="utf-8")
    assert copied.count(clause) == 1
    assert "同作用域、同键、同载荷" in copied
