"""Verification tests for Stage 3 companion kits: configs/, ide/, ai/, skills/."""

from __future__ import annotations

import json
import re
import shutil
import sys
import tomllib
from pathlib import Path

from examples.patterns.engineering_contracts import audit_library_pyproject_metadata
from tools._common import REPO_ROOT, check_markdown_links, run_utf8_subprocess

_LOCAL_MACHINE_PATH_RE = re.compile(r"(?:[A-Za-z]:\\(?:Users|Python)\\|/Users/|/home/)")


def _assert_no_local_machine_paths(text: str, label: str) -> None:
    assert "d:\\python" not in text.lower(), f"Hardcoded D:\\Python path in {label}"
    assert not _LOCAL_MACHINE_PATH_RE.search(text), (
        f"Hardcoded personal path in {label}"
    )


def _write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def test_downstream_configs_parse_portable_and_no_shadowing() -> None:
    configs_dir = REPO_ROOT / "configs"
    assert configs_dir.is_dir()

    # No literal pyproject.toml or ruff.toml inside configs/ (prevents shadowing)
    for forbidden in ("pyproject.toml", "ruff.toml", ".ruff.toml"):
        assert not list(configs_dir.rglob(forbidden))

    for name in (
        "new-project.pyproject.toml",
        "library.pyproject.toml",
        "legacy-adoption.pyproject.toml",
    ):
        path = configs_dir / name
        text = path.read_text(encoding="utf-8")
        _assert_no_local_machine_paths(text, f"configs/{name}")
        parsed = tomllib.loads(text)
        project = parsed["project"]
        assert project["requires-python"] == ">=3.11"
        assert parsed["tool"]["ruff"]["fix"] is False
        assert parsed["tool"]["ruff"]["target-version"] == "py311"
        assert parsed["tool"]["mypy"]["python_version"] == "3.11"
        if name != "library.pyproject.toml":
            assert parsed["tool"]["pytest"]["ini_options"]["pythonpath"] == ["."]

    lib_text = (configs_dir / "library.pyproject.toml").read_text(encoding="utf-8")
    assert audit_library_pyproject_metadata(lib_text) == []


def test_downstream_new_project_template_end_to_end_smoke(tmp_path: Path) -> None:
    """Copy configs/new-project.pyproject.toml to an isolated project and run Ruff/mypy/pytest."""
    proj = tmp_path / "downstream_app"
    proj.mkdir()
    shutil.copy2(
        REPO_ROOT / "configs" / "new-project.pyproject.toml",
        proj / "pyproject.toml",
    )

    compliant_src = (
        '"""Compliant sample module."""\n\n'
        "from __future__ import annotations\n\n"
        "from datetime import UTC, datetime\n"
        "from pathlib import Path\n\n\n"
        "def record_label(sku: str, items: list[str] | None = None) -> list[str]:\n"
        "    if items is None:\n"
        "        items = []\n"
        "    stamp = datetime.now(UTC).isoformat()\n"
        '    items.append(f"{sku}:{stamp}")\n'
        "    return items\n\n\n"
        "def read_note(path: Path) -> str:\n"
        '    with path.open("r", encoding="utf-8") as handle:\n'
        "        return handle.read()\n"
    )
    _write_lf(proj / "app" / "__init__.py", "")
    _write_lf(proj / "app" / "service.py", compliant_src)
    _write_lf(
        proj / "tests" / "test_service.py",
        "from pathlib import Path\n\n"
        "from app.service import read_note, record_label\n\n\n"
        "def test_smoke(tmp_path: Path) -> None:\n"
        '    res = record_label("A001")\n'
        "    assert len(res) == 1\n"
        '    p = tmp_path / "note.txt"\n'
        '    p.write_text("ok", encoding="utf-8")\n'
        '    assert read_note(p) == "ok"\n',
    )

    # 1. Compliant code passes Ruff format --check, Ruff check (read-only), mypy, pytest
    fmt_res = run_utf8_subprocess(
        [
            sys.executable,
            "-m",
            "ruff",
            "format",
            "--check",
            "--no-cache",
            "app",
            "tests",
        ],
        proj,
    )
    assert fmt_res.returncode == 0, fmt_res.stdout + fmt_res.stderr

    lint_res = run_utf8_subprocess(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--no-cache",
            "--no-fix",
            "--no-fix-only",
            "app",
            "tests",
        ],
        proj,
    )
    assert lint_res.returncode == 0, lint_res.stdout + lint_res.stderr
    assert lint_res.stderr.strip() == "", f"Unexpected Ruff stderr: {lint_res.stderr!r}"

    mypy_res = run_utf8_subprocess(
        [
            sys.executable,
            "-m",
            "mypy",
            "--config-file",
            str(proj / "pyproject.toml"),
            "--cache-dir",
            str(tmp_path / "mypy_cache"),
            "--no-native-parser",
            "app",
            "tests",
        ],
        proj,
    )
    assert mypy_res.returncode == 0, mypy_res.stdout + mypy_res.stderr

    # Do not let python -m implicitly supply the application import path.
    pytest_res = run_utf8_subprocess(
        [
            sys.executable,
            "-P",
            "-m",
            "pytest",
            "-c",
            str(proj / "pyproject.toml"),
            "-o",
            f"cache_dir={tmp_path / 'pytest_cache'}",
            f"--basetemp={tmp_path / 'basetemp'}",
        ],
        proj,
    )
    assert pytest_res.returncode == 0, pytest_res.stdout + pytest_res.stderr

    # 2. Intentional violations are caught by the extended downstream rule set
    bad_src = (
        "from datetime import datetime\n"
        "import pickle\n"
        "import subprocess\n"
        "from math import *\n\n\n"
        "def bad_defaults(\n"
        "    xs: list[int] = [],\n"
        "    ts: datetime = datetime.now(),\n"
        ") -> list[int]:\n"
        "    if xs == None:\n"
        "        return []\n"
        "    callbacks = []\n"
        "    for idx in range(2):\n"
        "        callbacks.append(lambda: idx)\n"
        "    try:\n"
        '        with open("x.txt") as handle:\n'
        "            _ = pickle.loads(handle.read().encode())\n"
        '        subprocess.run("echo hi", shell=True, check=False)\n'
        "    except ValueError:\n"
        '        raise RuntimeError("lost cause")\n'
        "    except:\n"
        "        pass\n"
        "    return [fn() for fn in callbacks]\n\n\n"
        "def bad_type_call() -> int:\n"
        '    return bad_defaults("wrong")  # type mismatch\n'
    )
    _write_lf(proj / "bad_sample.py", bad_src)

    bad_lint = run_utf8_subprocess(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--no-cache",
            "--no-fix",
            "--no-fix-only",
            "--output-format",
            "json",
            "bad_sample.py",
        ],
        proj,
    )
    assert bad_lint.returncode == 1
    findings = json.loads(bad_lint.stdout)
    codes = {item["code"] for item in findings}
    expected_ruff_codes = {
        "B006",
        "B008",
        "B023",
        "B904",
        "E711",
        "E722",
        "F403",
        "DTZ005",
        "S301",
        "S602",
    }
    missing_codes = expected_ruff_codes - codes
    assert not missing_codes, f"Missing expected downstream Ruff codes: {missing_codes}"

    bad_mypy = run_utf8_subprocess(
        [
            sys.executable,
            "-m",
            "mypy",
            "--config-file",
            str(proj / "pyproject.toml"),
            "--cache-dir",
            str(tmp_path / "mypy_cache_bad"),
            "--no-native-parser",
            "bad_sample.py",
        ],
        proj,
    )
    assert bad_mypy.returncode == 1
    assert "[arg-type]" in bad_mypy.stdout


def test_ide_vscode_templates_valid_json_and_portable() -> None:
    ext_path = REPO_ROOT / "ide" / "vscode" / "extensions.json"
    set_path = REPO_ROOT / "ide" / "vscode" / "settings.json"

    ext_text = ext_path.read_text(encoding="utf-8")
    set_text = set_path.read_text(encoding="utf-8")
    _assert_no_local_machine_paths(ext_text, "ide/vscode/extensions.json")
    _assert_no_local_machine_paths(set_text, "ide/vscode/settings.json")

    ext_data = json.loads(ext_text)
    assert ext_data["recommendations"] == [
        "ms-python.python",
        "ms-python.vscode-pylance",
        "charliermarsh.ruff",
        "ms-python.mypy-type-checker",
    ]
    set_data = json.loads(set_text)
    assert set_data["ruff.importStrategy"] == "fromEnvironment"
    assert set_data["mypy-type-checker.importStrategy"] == "fromEnvironment"
    assert set_data["[python]"]["editor.defaultFormatter"] == "charliermarsh.ruff"
    assert set_data["python.testing.pytestEnabled"] is True


def test_ai_templates_and_skill_portability() -> None:
    # Downstream AI templates must not embed repo-internal maintenance commands or local paths
    for rel in (
        "ai/AGENTS.md",
        "ai/CLAUDE.md",
        "ai/.cursor/rules/lingxiao-python.mdc",
        "ai/.github/copilot-instructions.md",
    ):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        _assert_no_local_machine_paths(text, rel)
        assert "tools.verify" not in text
        assert "tools.generate" not in text

    # Skill entry frontmatter and standalone portability (no links escaping skill dir)
    skill_dir = REPO_ROOT / "skills" / "modern-python-guidelines"
    skill_md = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    assert skill_md.startswith("---\n")
    assert "name: modern-python-guidelines\n" in skill_md
    assert "license: Apache-2.0\n" in skill_md
    _assert_no_local_machine_paths(skill_md, "skills/modern-python-guidelines/SKILL.md")

    rel_md_files = [
        p.relative_to(skill_dir).as_posix() for p in sorted(skill_dir.rglob("*.md"))
    ]
    assert len(rel_md_files) == 5
    _, _, link_errors = check_markdown_links(skill_dir, rel_md_files)
    assert link_errors == []

    # Verify zero markdown links escape outside skills/modern-python-guidelines/
    escape_re = re.compile(r"\]\(\.\./\.\./")
    for rel_md in rel_md_files:
        content = (skill_dir / rel_md).read_text(encoding="utf-8")
        assert not escape_re.search(content), f"Escaping relative link in {rel_md}"
        _assert_no_local_machine_paths(content, rel_md)


def test_github_actions_workflow_structure_and_pinning() -> None:
    """Validate local .github/workflows/verify.yml structure, pinning, and boundaries."""
    wf_path = REPO_ROOT / ".github" / "workflows" / "verify.yml"
    assert wf_path.is_file()
    text = wf_path.read_text(encoding="utf-8")
    _assert_no_local_machine_paths(text, ".github/workflows/verify.yml")

    # Minimal permissions, pinned verified actions, exact Python matrix, no remote deploy
    assert "contents: read" in text
    assert "actions/checkout@v7" in text
    assert "astral-sh/setup-uv@v10.4.2" in text
    assert 'version: "0.13.15"' in text
    assert "actions/setup-node@v7" in text
    for ver in ("3.11.18", "3.14.11", "3.15.3"):
        assert f'"{ver}"' in text
    assert "uv lock --check" in text
    assert "uv sync --locked" in text
    assert "-m tools.generate --check" in text
    assert "-m tools.check_diagnostics" in text
    assert "-m tools.verify --expected-python" in text
    assert "-m examples.replenishment examples/data/mixed.jsonl" in text
    assert "-m tools.check_windows_runner" in text
    assert "npm --prefix site ci" in text
    assert "npm --prefix site run docs:build" in text
    assert "-m tools.check_site" in text
    assert "deploy-pages" not in text
    assert "git push" not in text
