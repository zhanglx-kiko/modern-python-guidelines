"""Reproduce the exact reader kit without requiring Git or network access."""

from __future__ import annotations

import io
import json
import re
import shutil
import zipfile
from hashlib import sha256
from pathlib import Path

import pytest

from tools._common import REPO_ROOT, check_markdown_links
from tools.generate import generate_artifacts
from tools.package_ai import package, render_kit


def _snapshot(root: Path) -> Path:
    for name in (
        "handbook",
        "generated",
        "examples",
        "fixtures",
        "tests",
        "tools",
        "skills",
        "ai",
    ):
        shutil.copytree(
            REPO_ROOT / name, root / name, ignore=shutil.ignore_patterns("__pycache__")
        )
    for name in ("HANDBOOK_VERSION", "LICENSE", "README.md", "README_EN.md"):
        shutil.copyfile(REPO_ROOT / name, root / name)
    return root


def test_snapshot_kit_is_reproducible_and_portable(tmp_path: Path) -> None:
    root = _snapshot(tmp_path / "source")
    for name in ("AGENTS.md", "ai/.env", "ai/.github/private.yml", "ai/unrelated.md"):
        (root / name).write_bytes(b"not for distribution\n")
    data = render_kit(root)
    assert data == render_kit(root)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = set(archive.namelist())
        assert len(names) == len(archive.namelist())
        assert all(
            not Path(p).is_absolute() and ".." not in Path(p).parts for p in names
        )
        assert {n for n in names if n.startswith("ai/")} == {
            "ai/README.md",
            "ai/agent-protocol.md",
            "ai/profiles.toml",
            "ai/route.py",
            "ai/rule.py",
            "ai/tasks.md",
            "ai/evaluation.md",
            "ai/AGENTS.md",
            "ai/CLAUDE.md",
            "ai/.cursor/rules/lingxiao-python.mdc",
            "ai/.github/copilot-instructions.md",
        }
        assert not {"AGENTS.md", "pyproject.toml", "uv.lock"} & names
        assert not any(n.startswith((".git", "target/", "site/")) for n in names)
        assert archive.read("LICENSE") == (REPO_ROOT / "LICENSE").read_bytes()
        manifest = json.loads(archive.read("MANIFEST.json"))
        assert manifest["source"] == {"head": None, "state": "snapshot"}
        assert manifest["entry"] == "ai/README.md"
        assert manifest["license"] == "Apache-2.0"
        assert manifest["files"] == {
            n: sha256(archive.read(n)).hexdigest() for n in names - {"MANIFEST.json"}
        }
        for base in ("skills/modern-python-guidelines", "handbook/rules"):
            for path in (root / base).rglob("*.md"):
                assert (
                    archive.read(path.relative_to(root).as_posix()) == path.read_bytes()
                )
        dest = tmp_path / "reader"
        archive.extractall(dest)
    docs = [name for name in names if name.endswith((".md", ".mdc"))]
    assert check_markdown_links(dest, docs)[2] == []
    assert (dest / "ai/AGENTS.md").read_bytes() == (root / "ai/AGENTS.md").read_bytes()


def test_package_rejects_tampering_even_with_forged_digest(tmp_path: Path) -> None:
    root = _snapshot(tmp_path / "source")
    out = root / "target/kit"
    for invalid in (tmp_path, root / "target", root / "target/../publish"):
        with pytest.raises(ValueError):
            package(root, invalid, check=False)
    digest = package(root, out, check=False)
    with pytest.raises(FileExistsError):
        package(root, out, check=False)
    assert package(root, out, check=True) == digest
    archive = out / "ai-kit.zip"
    sidecar = out / "ai-kit.zip.sha256"
    sidecar.write_bytes(b"invalid\n")
    with pytest.raises(ValueError):
        package(root, out, check=True)
    with zipfile.ZipFile(archive, "a") as amended:
        amended.writestr("AGENTS.md", b"unexpected")
    forged = sha256(archive.read_bytes()).hexdigest()
    sidecar.write_bytes(f"{forged}  ai-kit.zip\n".encode())
    with pytest.raises(ValueError):
        package(root, out, check=True)
    archive.unlink()
    with pytest.raises(ValueError):
        package(root, out, check=True)


def test_package_tracks_version_and_rejects_incomplete_sources(tmp_path: Path) -> None:
    root = _snapshot(tmp_path / "source")
    out = root / "target/kit"
    package(root, out, check=False)
    version = root / "HANDBOOK_VERSION"
    sample = "98.76.54" if version.read_bytes() != b"98.76.54\n" else "98.76.55"
    version.write_bytes(f"{sample}\n".encode())
    with pytest.raises(ValueError):
        render_kit(root)
    assert generate_artifacts(root, check=False) == []
    with pytest.raises(ValueError):
        package(root, out, check=True)
    with zipfile.ZipFile(io.BytesIO(render_kit(root))) as archive:
        assert json.loads(archive.read("MANIFEST.json"))["handbook_version"] == sample
        assert (
            json.loads(archive.read("generated/rules.json"))["handbook_version"]
            == sample
        )
    guide = root / "ai/README.md"
    content = guide.read_bytes()
    guide.write_bytes(content + b"[missing](./missing.md)\n")
    with pytest.raises(ValueError):
        render_kit(root)
    guide.write_bytes(content)
    (root / "ai/.github/copilot-instructions.md").unlink()
    with pytest.raises(FileNotFoundError):
        render_kit(root)


def test_package_rejects_profile_with_unknown_rule(tmp_path: Path) -> None:
    root = _snapshot(tmp_path / "source")
    profiles = root / "ai/profiles.toml"
    profiles.write_text(
        profiles.read_text(encoding="utf-8").replace(
            '"PY-MOD-001"', '"PY-UNKNOWN-999"', 1
        ),
        encoding="utf-8",
        newline="\n",
    )
    with pytest.raises(ValueError, match="unknown rules"):
        render_kit(root)


def test_package_rejects_profile_rule_list_with_non_string_item(tmp_path: Path) -> None:
    root = _snapshot(tmp_path / "source")
    profiles = root / "ai/profiles.toml"
    profiles.write_text(
        profiles.read_text(encoding="utf-8").replace(
            'baseline_rules = ["PY-SEC-001", "PY-VAL-001", "PY-TST-001"]',
            'baseline_rules = ["PY-SEC-001", { invalid = true }]',
            1,
        ),
        encoding="utf-8",
        newline="\n",
    )
    with pytest.raises(
        ValueError, match="baseline_rules must be a non-empty string list"
    ):
        render_kit(root)


def test_package_rejects_profile_with_missing_machine_fields(tmp_path: Path) -> None:
    root = _snapshot(tmp_path / "source")
    profiles = root / "ai/profiles.toml"
    broken, count = re.subn(
        r"(?m)(^\[profiles\.library\]\n[^\[]*?^)signals = .*",
        r"\1signals = []",
        profiles.read_text(encoding="utf-8"),
    )
    assert count == 1
    profiles.write_text(broken, encoding="utf-8", newline="\n")
    with pytest.raises(ValueError, match="profiles.library.signals"):
        render_kit(root)
