"""Exercise handbook identity changes and drift only on private copies."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from tests.test_generate import _copy_project_subset
from tools._common import REPO_ROOT
from tools._docs_check import verify_docs_contracts
from tools._version import UNRELEASED, read_handbook_version
from tools.check_site import Page, _check_page, _check_source_links
from tools.generate import generate_artifacts


def test_version_requires_one_strict_ascii_line(tmp_path: Path) -> None:
    source = tmp_path / "HANDBOOK_VERSION"
    with pytest.raises(ValueError, match="HANDBOOK_VERSION"):
        read_handbook_version(tmp_path)
    for invalid in (
        b"",
        b"\n",
        b" Unreleased\n",
        b"unreleased\n",
        b"Unreleased\n\n",
        b"1.2.3",
        b"1.2.3\r\n",
        b"1.02.3\n",
        b"1.2.3-rc.1\n",
        b"v1.2.3\n",
        b"1.2\n",
        b"../main\n",
        b"\xef\xbb\xbf1.2.3\n",
    ):
        source.write_bytes(invalid)
        with pytest.raises(ValueError, match="HANDBOOK_VERSION"):
            read_handbook_version(tmp_path)
    for valid in ("Unreleased", "0.0.0", "12.30.4"):
        source.write_bytes((valid + "\n").encode("ascii"))
        assert read_handbook_version(tmp_path) == valid


def test_changelog_keeps_unreleased_above_current_version() -> None:
    version = read_handbook_version(REPO_ROOT)
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    headings = [
        line.removeprefix("## ")
        for line in changelog.splitlines()
        if line.startswith("## ")
    ]
    assert headings[0] == UNRELEASED and headings.count(UNRELEASED) == 1
    if version != UNRELEASED:
        assert headings[1] == version and headings.count(version) == 1


def test_site_rejects_mixed_refs_and_missing_sources(tmp_path: Path) -> None:
    (tmp_path / "ai").mkdir()
    (tmp_path / "ai/AGENTS.md").write_bytes(b"template\n")
    repo = "https://github.com/zhanglx-kiko/modern-python-guidelines"
    for ref, stale in (("v97.0.42", "main"), ("main", "v97.0.42")):
        link = f'<a href="{repo}/blob/{ref}/ai/AGENTS.md#notes">Template</a>'
        tree = f'<a href="{repo}/tree/{ref}/ai/">AI</a>'
        _check_source_links(tmp_path, {"ai": Page(link + tree)}, ref)
        for invalid in (
            link.replace(ref, stale),
            tree.replace(ref, stale),
            link.replace("AGENTS.md", "missing.md"),
            link.replace("AGENTS.md", "agents.md"),
            tree.replace("tree", "blob"),
        ):
            with pytest.raises(ValueError, match="repository source"):
                _check_source_links(tmp_path, {"ai": Page(link + invalid)}, ref)


def test_version_propagation_and_individual_drift(tmp_path: Path) -> None:
    root = _copy_project_subset(tmp_path / "candidate")
    shutil.copy2(REPO_ROOT / "CONTRIBUTING.md", root)
    source = root / "HANDBOOK_VERSION"
    catalog = root / "generated/rules.json"
    original = catalog.read_bytes()
    for invalid in (b"", b"v1.2.3\n"):
        source.write_bytes(invalid)
        for check in (False, True):
            errors = generate_artifacts(root, check=check)
            assert any("HANDBOOK_VERSION" in error for error in errors)
            assert catalog.read_bytes() == original

    source.write_bytes(b"Unreleased\n")
    assert generate_artifacts(root) == []
    assert json.loads(catalog.read_bytes())["release_status"] == "unreleased"
    source.write_bytes(b"97.0.42\n")
    assert generate_artifacts(root, check=True)
    assert generate_artifacts(root) == []
    assert generate_artifacts(root, check=True) == []
    assert verify_docs_contracts(root) == []
    payload = json.loads(catalog.read_bytes())
    assert payload["handbook_version"] == "97.0.42"
    assert payload["release_status"] == "versioned"

    skill = root / "skills/modern-python-guidelines"
    refs = sorted((skill / "references").glob("*.md"))
    assert len(refs) == 5
    routing = root / "generated/agent-routing.json"
    outputs = [
        root / "README.md",
        root / "README_EN.md",
        root / "handbook/README.md",
        root / "generated/rules.en.md",
        skill / "SKILL.md",
        *refs,
        catalog,
        routing,
    ]
    before = {path: path.read_bytes() for path in outputs}
    assert generate_artifacts(root) == []
    assert {path: path.read_bytes() for path in outputs} == before

    for path, data in before.items():
        assert b"97.0.42" in data
        drift = data.replace(b"97.0.42", b"97.0.41", 1)
        if path == root / "README_EN.md":
            drift += b"\nHistory: Unreleased, 97.0.42\n"
        path.write_bytes(drift)
        errors = generate_artifacts(root, check=True)
        assert len(errors) == 1 and path.relative_to(root).as_posix() in errors[0]
        if path == root / "README_EN.md":
            assert any("version mismatch" in err for err in verify_docs_contracts(root))
        assert path.read_bytes() == drift
        path.write_bytes(data)


def test_site_rejects_stale_version_and_wrong_asset_prefix() -> None:
    base = "/modern-python-guidelines/"
    assets = {base + "style.css", base + "app.js", base + "favicon.svg"}
    html = (
        '<meta name="handbook-version" content="97.0.42">'
        f'<link rel="icon" href="{base}favicon.svg">'
        f'<link rel="preload stylesheet" href="{base}style.css">'
        f'<script src="{base}app.js"></script>'
        '<span class="text">Lingxiao Edition (97.0.42)</span>'
    )
    route = base + "en/"
    _check_page(Page(html), route, base, "97.0.42", assets)
    for broken, reason in (
        (html.replace("97.0.42", "Unreleased", 1), "metadata"),
        (html.replace("(97.0.42)", "(Unreleased)"), "homepage"),
        (html.replace(base + "app.js", "/app.js"), "static resource"),
    ):
        with pytest.raises(ValueError, match=reason):
            _check_page(Page(broken), route, base, "97.0.42", assets)
