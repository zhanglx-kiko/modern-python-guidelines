"""Verify offline distribution and manual blind review bookkeeping."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from tools._common import REPO_ROOT
from tools.ai_evaluation import _questions, check, prepare
from tools.package_ai import render_kit


def test_only_the_selected_template_and_blind_materials_are_exported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    kit = render_kit(REPO_ROOT)
    guide = (REPO_ROOT / "ai/README.md").read_text(encoding="utf-8")
    questions = (REPO_ROOT / "ai/evaluation.md").read_text(encoding="utf-8")
    for client, template, parent in (
        ("codex", "AGENTS.md", ".agents"),
        ("antigravity", "AGENTS.md", ".agents"),
        ("claude", "CLAUDE.md", ".claude"),
        ("cursor", ".cursor/rules/lingxiao-python.mdc", ".cursor"),
        ("copilot", ".github/copilot-instructions.md", ".github"),
    ):
        assert f"](./{template})" in guide and f"`{parent}/skills/`" in guide
        run = prepare(kit, client, parent=tmp_path)
        project = run / "project"
        skill = project / parent / "skills/modern-python-guidelines"
        assert (project / template).read_bytes() == (
            REPO_ROOT / "ai" / template
        ).read_bytes()
        assert (skill / "SKILL.md").read_bytes() == (
            REPO_ROOT / "skills/modern-python-guidelines/SKILL.md"
        ).read_bytes()
        assert len(list((skill / "references").glob("*.md"))) == 4
        files = [p for p in project.rglob("*") if p.is_file()]
        assert len(files) == 8
        prompt = (project / "questions.py").read_text(encoding="utf-8")
        assert "维护者判据" not in prompt and "PY-FUN-001" not in prompt
        fences = questions.split("## 维护者判据")[0].split("```text\n")[1:]
        assert len(fences) == 4
        assert prompt.splitlines()[0] == "# A"
        for fence in fences:
            assert fence.split("```")[0] in prompt.replace("# ", "")
        assert check(kit, client, run, score=False)[1]
        with pytest.raises(ValueError):
            check(kit, client, run, score=True)
        unexpected = project / "other"
        unexpected.mkdir()
        with pytest.raises(ValueError):
            check(kit, client, run, score=False)
        unexpected.rmdir()
        extra = project / "answers.md"
        extra.write_text("rubric", encoding="utf-8")
        with pytest.raises(ValueError):
            check(kit, client, run, score=False)
        extra.unlink()
        (project / template).write_bytes(b"modified")
        with pytest.raises(ValueError):
            check(kit, client, run, score=False)


def test_malformed_questions_do_not_export_rubric() -> None:
    text = (REPO_ROOT / "ai/evaluation.md").read_text(encoding="utf-8")
    for broken in (
        text.replace("### B ", "### A "),
        text.replace("## 维护者判据", ""),
        text.replace("```text", "```", 1),
        text.replace("### C ", "answer\n### C "),
    ):
        with pytest.raises(ValueError):
            _questions(broken)


def test_review_needs_evidence_and_critical_errors_override_scores(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    kit = render_kit(REPO_ROOT)
    run = prepare(kit, "codex", parent=tmp_path)
    record = run / "record.json"
    report = json.loads(record.read_bytes())
    report.update(
        assistant="sample", client_version="sample", conditions="offline", blind=True
    )
    for row in report["reviews"].values():
        row.update(
            answer="Sample review text",
            excerpt="review",
            scores={"判定正确": 1, "边界完整": 1, "规则适用": 1, "证据可复现": 1},
            critical_error=False,
            comment="illustrative rating",
        )

    def submit() -> tuple[str, bool]:
        record.write_bytes(json.dumps(report).encode())
        return check(kit, "codex", run, score=True)

    summary, ok = submit()
    assert ok and "template=untested skill=untested" in summary
    assert "D=4/4,pass" in summary
    with pytest.raises(ValueError):
        check(kit, "antigravity", run, score=False)
    report["discovery"]["template"]["mode"] = "automatic"
    with pytest.raises(ValueError):
        submit()
    report["discovery"]["template"]["evidence"] = "sample trace"
    row = report["reviews"]["B"]
    row["critical_error"] = True
    summary, ok = submit()
    assert not ok and "B=4/4,fail" in summary
    row["critical_error"] = False
    row["scores"]["判定正确"] = 0
    assert not submit()[1]
    row["scores"]["判定正确"] = True
    with pytest.raises(ValueError):
        submit()
    row["scores"]["判定正确"] = 1
    row["excerpt"] = "fabricated"
    with pytest.raises(ValueError):
        submit()
    row["excerpt"] = "review"
    report["reviews"].pop("D")
    with pytest.raises(ValueError):
        submit()


def test_prepare_rejects_inherited_handbook_policy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(tempfile, "tempdir", str(REPO_ROOT / "target"))
    with pytest.raises(ValueError, match="outside the handbook"):
        prepare(b"", "codex")
