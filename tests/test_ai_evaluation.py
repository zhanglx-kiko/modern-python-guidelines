"""Verify offline distribution and manual blind review bookkeeping."""

from __future__ import annotations

import io
import json
import re
import shutil
import sys
import tempfile
import zipfile
from hashlib import sha256
from pathlib import Path
from typing import cast

import pytest

from tools._common import REPO_ROOT, run_utf8_subprocess
from tools.ai_evaluation import (
    _questions,
    _route_slice_map,
    check,
    materials,
    prepare,
    route_benchmark,
)
from tools.package_ai import render_kit


def test_only_the_selected_template_and_blind_materials_are_exported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    kit = render_kit(REPO_ROOT)
    guide = (REPO_ROOT / "ai/README.md").read_text(encoding="utf-8")
    questions = (REPO_ROOT / "ai/evaluation.md").read_text(encoding="utf-8")
    with zipfile.ZipFile(io.BytesIO(kit)) as archive:
        rules = {
            name: archive.read(name)
            for name in archive.namelist()
            if name.startswith("handbook/rules/")
        }
    assert "handbook/rules/PY-DBT-002.md" in rules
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
        assert (project / "agent-protocol.md").read_bytes() == (
            REPO_ROOT / "ai/agent-protocol.md"
        ).read_bytes()
        assert (project / "profiles.toml").read_bytes() == (
            REPO_ROOT / "ai/profiles.toml"
        ).read_bytes()
        assert (skill / "SKILL.md").read_bytes() == (
            REPO_ROOT / "skills/modern-python-guidelines/SKILL.md"
        ).read_bytes()
        assert len(list((skill / "references").glob("*.md"))) == 5
        files = {
            p.relative_to(project).as_posix() for p in project.rglob("*") if p.is_file()
        }
        assert files == {
            template,
            "LICENSE",
            "agent-protocol.md",
            "profiles.toml",
            "route.py",
            "rule.py",
            "generated/agent-routing.json",
            "questions.py",
            *rules,
            *(
                f"{parent}/{p.relative_to(REPO_ROOT).as_posix()}"
                for p in (REPO_ROOT / "skills/modern-python-guidelines").rglob("*.md")
            ),
        }
        for name, source in rules.items():
            assert (project / name).read_bytes() == source
        route = run_utf8_subprocess(
            [
                sys.executable,
                "-B",
                str(project / "route.py"),
                "修复默认列表共享的问题",
                "basket.py",
            ],
            cwd=project,
        )
        assert route.returncode == 0
        assert "PY-FUN-001" in route.stdout
        extracted = run_utf8_subprocess(
            [sys.executable, "-B", "rule.py", "PY-DBT-002"], cwd=project
        )
        assert extracted.returncode == 0 and extracted.decode_error is None
        assert extracted.stdout.startswith("# PY-DBT-002")
        assert re.findall(r"(?m)^## (.+)$", extracted.stdout.replace("\r\n", "\n")) == [
            "规则正文",
            "适用边界与例外",
        ]
        assert "唯一" in extracted.stdout and "SQLite" in extracted.stdout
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
        source_path = project / "handbook/rules/PY-DBT-002.md"
        source_path.write_bytes(b"modified")
        with pytest.raises(ValueError, match="unexpected material"):
            check(kit, client, run, score=False)
        source_path.unlink()
        with pytest.raises(ValueError, match="missing material"):
            check(kit, client, run, score=False)
        source_path.write_bytes(rules["handbook/rules/PY-DBT-002.md"])
        assert check(kit, client, run, score=False)[1]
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


def test_blind_materials_only_allow_unique_catalogued_sources() -> None:
    def sample(ids: list[str]) -> bytes:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for name in (
                "LICENSE",
                "ai/AGENTS.md",
                "ai/agent-protocol.md",
                "ai/profiles.toml",
                "ai/route.py",
                "ai/rule.py",
                "ai/evaluation.md",
                "handbook/rules/PY-FUN-001.md",
            ):
                z.writestr(name, (REPO_ROOT / name).read_bytes())
            z.writestr("handbook/rules/answers.md", "rubric")
            z.writestr("handbook/rules/../../answers.md", "rubric")
            catalog = {
                "schema_version": 1,
                "rule_count": len(ids),
                "rules": [{"id": rule_id} for rule_id in ids],
            }
            z.writestr("generated/agent-routing.json", json.dumps(catalog))
        return buf.getvalue()

    files = materials(sample(["PY-FUN-001"]), "codex")
    assert "handbook/rules/PY-FUN-001.md" in files
    assert not any(name.endswith("answers.md") for name in files)
    for ids in ([], ["../../answers"], ["PY-FUN-001", "PY-FUN-001"], ["PY-DBT-002"]):
        with pytest.raises(ValueError):
            materials(sample(ids), "codex")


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
    assert ok and (
        "template=untested protocol=untested profiles=untested "
        "skill=untested routing=untested" in summary
    )
    assert "D=4/4,pass" in summary
    with pytest.raises(ValueError):
        check(kit, "antigravity", run, score=False)
    report["discovery"]["template"]["mode"] = "automatic"
    with pytest.raises(ValueError):
        submit()
    report["discovery"]["template"]["evidence"] = "sample trace"
    report["discovery"]["routing"]["mode"] = "explicit"
    with pytest.raises(ValueError):
        submit()
    report["discovery"]["routing"]["evidence"] = "route trace"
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


def test_slices_are_counted_by_rule_heading_only(tmp_path: Path) -> None:
    references = Path("skills/modern-python-guidelines/references")
    shutil.copytree(REPO_ROOT / references, tmp_path / references)
    (tmp_path / "generated").mkdir()
    catalog = Path("generated/agent-routing.json")
    shutil.copyfile(REPO_ROOT / catalog, tmp_path / catalog)
    first = tmp_path / references / "01-foundations-types-exceptions.md"
    second = tmp_path / references / "02-resources-time-concurrency-db.md"
    first.write_bytes(b"See PY-DBT-002 for details.\n" + first.read_bytes())
    assert _route_slice_map(tmp_path)["PY-DBT-002"] == second.name
    first.write_bytes(first.read_bytes() + b"### PY-DBT-002: duplicate\n")
    with pytest.raises(ValueError, match="duplicate"):
        _route_slice_map(tmp_path)
    first.write_bytes(b"See PY-DBT-002 for details.\n")
    with pytest.raises(ValueError, match="differ"):
        _route_slice_map(tmp_path)


def test_route_benchmark_reports_fixed_regression_and_read_bytes() -> None:
    report = route_benchmark(REPO_ROOT)
    assert report["evidence_type"] == "fixed_regression"
    hashes = cast(dict[str, str], report["inputs_sha256"])
    for name in (
        "ai/route.py",
        "ai/rule.py",
        "ai/profiles.toml",
        "generated/agent-routing.json",
        "handbook/rules/PY-DBT-002.md",
    ):
        assert hashes[name] == sha256((REPO_ROOT / name).read_bytes()).hexdigest()
    metrics = cast(dict[str, int | float], report["metrics"])
    assert metrics["cases"] >= 10
    assert metrics["exact_case_hit_rate"] == 1.0
    assert metrics["profile_recall"] == 1.0
    assert metrics["rule_recall"] == 1.0
    assert metrics["profile_false_positives"] == 0
    assert metrics["rule_false_positives"] == 0
    assert metrics["reference_bytes_total"] > metrics["routing_card_bytes"]
    assert metrics["reference_bytes_average"] > 0
    assert metrics["bounded_reference_bytes_total"] < metrics["reference_bytes_total"]
    assert metrics["bounded_savings_ratio"] > 0
    assert metrics["bounded_rule_bytes_average"] > 0
    assert metrics["script_reference_bytes_total"] == (
        metrics["router_output_bytes_total"] + metrics["bounded_rule_bytes_total"]
    )
    assert metrics["script_savings_ratio"] > metrics["bounded_savings_ratio"]
    completed = run_utf8_subprocess(
        [sys.executable, "-m", "tools.ai_evaluation", "route-benchmark"],
        cwd=REPO_ROOT,
    )
    assert completed.returncode == 0
    assert json.loads(completed.stdout) == report
    first = json.loads(completed.stdout)["cases_detail"][0]
    route = run_utf8_subprocess(
        [sys.executable, "-B", "ai/route.py", first["task"], *first["paths"]],
        cwd=REPO_ROOT,
    )
    assert route.returncode == 0
    assert first["router_output_bytes"] == len(
        route.stdout.replace("\r\n", "\n").encode("utf-8")
    )
