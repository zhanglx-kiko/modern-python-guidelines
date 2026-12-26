"""Keep the reviewed workflow boundaries explicit without a second YAML parser."""

from __future__ import annotations

import re
import shutil
from hashlib import sha256
from pathlib import Path

import pytest

from tools._common import REPO_ROOT
from tools.verify import _check_hygiene_and_links


def _assert_read_only(workflows: Path) -> None:
    raw = (workflows / "verify.yml").read_bytes()
    text = raw.decode()
    assert text.count("permissions:") == 1
    assert "\npermissions:\n  contents: read\n\n" in text
    assert "write" not in text
    assert "deploy-pages" not in text and "upload-pages-artifact" not in text
    assert "tools.check_site" in text and "tools.check_windows_runner" in text
    # Fail closed on added jobs, shell steps, alternate YAML spellings or actions.
    # Review the complete workflow before updating either approved digest.
    assert (
        sha256(raw).hexdigest()
        == "4c2a17489a03710b8107e5bf3a29743675cfa3f7c4278050f93b854bde00c529"
    )


def _assert_manual_pages(workflows: Path) -> None:
    template = workflows / "pages.yml.example"
    active = workflows / "pages.yml"
    assert active.is_file() and not template.exists()
    raw = active.read_bytes()
    text = raw.decode()
    top, jobs = text.split("\njobs:\n")
    assert "\non:\n  workflow_dispatch:\n" in top
    assert "      candidate:\n" in top and "        required: true\n" in top
    assert not re.search(r"push:|pull_request|workflow_run:|schedule:|tags:", text)
    assert "\npermissions: {}\n" in top
    assert re.findall(r"^  ([\w-]+):$", jobs, re.MULTILINE) == ["build", "deploy"]
    build, deploy = jobs.split("\n  deploy:\n")
    assert "github.repository == 'zhanglx-kiko/modern-python-guidelines'" in build
    for job in (build, deploy):
        assert (
            "github.ref == 'refs/heads/main' && github.sha == inputs.candidate" in job
        )
    assert "permissions:\n      contents: read\n" in build
    assert "write" not in build
    steps = [
        "ref: ${{ github.sha }}",
        "fetch-depth: 0",
        "persist-credentials: false",
        'test "$(git rev-parse HEAD)" = "$GITHUB_SHA"',
        'test "$(git rev-parse --verify refs/remotes/origin/main)" = "$GITHUB_SHA"',
        "tools.verify --expected-python",
        'test "$version" != Unreleased',
        "refs/tags/v${version}^{commit}",
        "npm --prefix site ci",
        "npm --prefix site run docs:build",
        "tools.check_site",
        "worktree=$(git status --porcelain --untracked-files=all)",
        'test -z "$worktree"',
        "actions/upload-pages-artifact@",
        "path: target/site-dist",
    ]
    assert all(step in build for step in steps)
    indices = [build.index(step) for step in steps]
    assert indices == sorted(indices)
    assert "needs: build\n    if: success()" in deploy
    assert "permissions:\n      pages: write\n      id-token: write\n" in deploy
    assert "name: github-pages" in deploy
    assert deploy.count("uses:") == 1 and "uses: actions/deploy-pages@" in deploy
    assert "run:" not in deploy
    assert (
        sha256(raw).hexdigest()
        == "36069114cb65d181bd64bd89a2242ec448171cbf1aa61c4b84a24e81bf39d059"
    )


def test_active_pages_and_read_only_verify_preserve_links_and_boundaries() -> None:
    workflows = REPO_ROOT / ".github/workflows"
    _assert_read_only(workflows)
    _assert_manual_pages(workflows)
    result = _check_hygiene_and_links(REPO_ROOT)
    assert result.passed, result.detail


def test_workflow_guards_reject_extra_privilege_or_trigger(tmp_path: Path) -> None:
    workflows = REPO_ROOT / ".github/workflows"
    verify = tmp_path / "verify.yml"
    read_only = (workflows / "verify.yml").read_bytes()
    verify.write_bytes(read_only.replace(b"contents: read", b"contents: write"))
    with pytest.raises(AssertionError):
        _assert_read_only(tmp_path)
    pages = tmp_path / "pages.yml"
    original = (workflows / "pages.yml").read_bytes()
    for before, after in (
        (b"on:\n", b"on:\n  push:\n"),
        (b"contents: read", b"contents: write"),
        (b"id-token: write", b"id-token: write\n      contents: write"),
        (b" && github.sha == inputs.candidate", b""),
        (b"refs/remotes/origin/main", b"HEAD"),
        (b"refs/tags/v${version}^{commit}", b"HEAD"),
        (b"--untracked-files=all)", b"--untracked-files=all || true)"),
    ):
        assert before in original
        pages.write_bytes(original.replace(before, after, 1))
        with pytest.raises(AssertionError):
            _assert_manual_pages(tmp_path)
    pages.write_bytes(original)
    template = tmp_path / "pages.yml.example"
    shutil.copyfile(pages, template)
    with pytest.raises(AssertionError):
        _assert_manual_pages(tmp_path)
    pages.unlink()
    with pytest.raises(AssertionError):
        _assert_manual_pages(tmp_path)
