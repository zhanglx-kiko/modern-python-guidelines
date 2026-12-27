"""Build or reproduce the downstream AI kit from this checkout, without Git writes."""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
import tempfile
import tomllib
import zipfile
from hashlib import sha256
from pathlib import Path

from tools._common import (
    REPO_ROOT,
    check_markdown_links,
    check_text_hygiene,
    run_utf8_subprocess,
    safe_write_line,
)
from tools._docs_check import _verify_license_file
from tools._rules import CHAPTER_FILES, load_all_rules
from tools._version import read_handbook_version
from tools.generate import (
    AGENT_ROUTING_REFERENCE,
    SKILL_REF_SLICES,
    generate_artifacts,
)

_ARCHIVE = "ai-kit.zip"
_SKILL = "skills/modern-python-guidelines"
# Include only the public material and source evidence used by the handbook.
_FIXED = {
    "LICENSE",
    "HANDBOOK_VERSION",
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
    f"{_SKILL}/SKILL.md",
    f"{_SKILL}/references/04-rule-index-and-chapters.md",
    f"{_SKILL}/references/{AGENT_ROUTING_REFERENCE}",
    *(f"{_SKILL}/references/{name}" for name, *_ in SKILL_REF_SLICES),
    "generated/rules.json",
    "generated/agent-routing.json",
    "generated/rules.en.md",
    "handbook/README.md",
    "handbook/conventions.md",
    "handbook/version-policy.md",
    *CHAPTER_FILES.values(),
    "examples/data/mixed.jsonl",
    "examples/replenishment/__main__.py",
    "examples/replenishment/__init__.py",
    "fixtures/violations/untyped_function.py",
    "tests/test_generate.py",
    "tests/test_check_diagnostics.py",
    "tools/_common.py",
    "tools/_pytest_audit_plugin.py",
    "tools/check_diagnostics.py",
}
# These maintenance links in the reading guide and chapters require the full
# checkout. Keep their exact source paths visible without installing repo policy.
_SOURCE_ONLY = re.compile(
    r"\[([^\]\n]+)\]\((?:\.\./){1,2}"
    r"(AGENTS\.md|\.github/workflows/verify\.yml|README\.md|CONTRIBUTING\.md|"
    r"site/README\.md|integrations/README\.md|CHANGELOG\.md|configs/(?:README\.md|new-project\.pyproject\.toml))\)"
)


def _require_nonempty_string_list(value: object, label: str) -> list[str]:
    """Validate a TOML array used by the downstream AI kit contract."""
    if (
        not isinstance(value, list)
        or not value
        or any(not isinstance(item, str) or not item.strip() for item in value)
    ):
        raise ValueError(f"ai/profiles.toml {label} must be a non-empty string list")
    return [item.strip() for item in value]


def _require_nonempty_string(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"ai/profiles.toml {label} must be a non-empty string")
    return value.strip()


def _require_rule_id_list(value: object, label: str) -> list[str]:
    values = _require_nonempty_string_list(value, label)
    if any(not re.fullmatch(r"PY-[A-Z]+-[0-9]{3}", item) for item in values):
        raise ValueError(f"ai/profiles.toml {label} contains an invalid rule ID")
    return values


def _source(root: Path) -> dict[str, str | None]:
    if not (root / ".git").exists():
        return {"state": "snapshot", "head": None}

    def git(*args: str) -> str:
        result = run_utf8_subprocess(["git", "--no-optional-locks", *args], root)
        if result.returncode:
            raise ValueError("Git provenance check failed")
        return result.stdout.strip()

    head = git("rev-parse", "--verify", "HEAD")
    if not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", head):
        raise ValueError("Invalid source commit")
    dirty = git("status", "--porcelain=v1", "--untracked-files=all")
    return {"state": "dirty" if dirty else "clean", "head": head}


def _material(root: Path) -> dict[str, bytes]:
    if _verify_license_file(root) or generate_artifacts(root, check=True):
        raise ValueError("Check LICENSE and run tools.generate --check")
    names = _FIXED.copy()
    rules = load_all_rules(root)
    profiles_path = root / "ai" / "profiles.toml"
    try:
        profiles = tomllib.loads(profiles_path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ValueError("Invalid ai/profiles.toml") from exc
    profile_table = profiles.get("profiles")
    baseline = profiles.get("baseline_rules")
    known_ids = {rule.rule_id for rule in rules}
    if profiles.get("schema_version") != 1:
        raise ValueError("ai/profiles.toml schema_version must be 1")
    if not isinstance(profile_table, dict) or not profile_table:
        raise ValueError("ai/profiles.toml must define non-empty [profiles]")
    baseline_ids = _require_rule_id_list(baseline, "baseline_rules")
    declared_ids = set(baseline_ids)
    for name, profile in profile_table.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("ai/profiles.toml profile names must be non-empty strings")
        if not isinstance(profile, dict):
            raise ValueError(f"ai/profiles.toml profile {name!r} must be a table")
        _require_nonempty_string(profile.get("title_zh"), f"profiles.{name}.title_zh")
        _require_nonempty_string_list(
            profile.get("signals"), f"profiles.{name}.signals"
        )
        focus_rules = _require_rule_id_list(
            profile.get("focus_rules"), f"profiles.{name}.focus_rules"
        )
        _require_nonempty_string_list(
            profile.get("verification"), f"profiles.{name}.verification"
        )
        _require_nonempty_string_list(
            profile.get("stop_conditions"), f"profiles.{name}.stop_conditions"
        )
        declared_ids.update(focus_rules)
    if not declared_ids <= known_ids:
        missing = sorted(declared_ids - known_ids)
        raise ValueError(f"ai/profiles.toml references unknown rules: {missing}")

    for rule in rules:
        names.add(rule.source_path)
        evidence = {ref.path for ref in rule.compliant_examples}
        evidence.update(ref.path for ref in rule.violation_examples)
        evidence.update(test.path for test in rule.behavior_tests)
        evidence.update(
            t.diagnostic_fixture for t in rule.tools if t.diagnostic_fixture
        )
        for name in evidence:
            if not re.fullmatch(
                r"(?:examples/(?:patterns|replenishment)|"
                r"fixtures/(?:counterexamples|violations)|tests)/[a-z0-9_]+\.py",
                name,
            ):
                raise ValueError("Unexpected rule evidence path")
            names.add(name)

    originals: dict[str, bytes] = {}
    files = {}
    for name in sorted(names):
        path = root / name
        if path.resolve(strict=True) != path or not path.is_file():
            raise ValueError("Expected a regular source file")
        data = path.read_bytes()
        originals[name] = data
        if not data.strip():
            raise ValueError("Empty kit material")
        if name == "handbook/README.md" or name in CHAPTER_FILES.values():
            data = _SOURCE_ONLY.sub(
                r"\1（同版源码 `\2`）", data.decode("utf-8")
            ).encode("utf-8")
        files[name] = data

    # Resolve links against exactly what a reader receives, never the checkout.
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        for name, data in files.items():
            dest = directory / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        docs = [name for name in files if name.endswith((".md", ".mdc"))]
        if check_text_hygiene(directory)[1] or check_markdown_links(directory, docs)[2]:
            raise ValueError("Invalid kit text or unresolved offline reference")
    if any((root / name).read_bytes() != data for name, data in originals.items()):
        raise ValueError("Kit material changed while building")
    return files


def render_kit(root: Path) -> bytes:
    root = root.resolve()
    source = _source(root)
    files = _material(root)
    version = read_handbook_version(root)
    if source != _source(root) or files["HANDBOOK_VERSION"] != f"{version}\n".encode():
        raise ValueError("Source changed while building")
    if source["state"] == "clean":
        tracked = run_utf8_subprocess(
            ["git", "--no-optional-locks", "ls-files", "-z"], root
        )
        if tracked.returncode or not files.keys() <= set(tracked.stdout.split("\0")):
            raise ValueError("Clean kits require tracked sources")
    manifest = {
        "handbook_version": version,
        "source": source,
        "entry": "ai/README.md",
        "license": "Apache-2.0",
        "files": {name: sha256(data).hexdigest() for name, data in files.items()},
    }
    files["MANIFEST.json"] = (
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    ).encode()
    buffer = io.BytesIO()
    # Stored members, fixed date, platform and mode avoid zlib and OS drift.
    with zipfile.ZipFile(buffer, "w") as archive:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, files[name])
    return buffer.getvalue()


def package(root: Path, output: Path, *, check: bool) -> str:
    target = root.resolve() / "target"
    dest = output.resolve()
    if target.resolve() != target or dest == target or not dest.is_relative_to(target):
        raise ValueError("Choose a new directory below target/")
    data = render_kit(root)
    digest = sha256(data).hexdigest()
    checksum = f"{digest}  {_ARCHIVE}\n".encode("ascii")
    archive = dest / _ARCHIVE
    sidecar = dest / f"{_ARCHIVE}.sha256"
    if not check:
        dest.mkdir(parents=True, exist_ok=False)
        archive.write_bytes(data)
        sidecar.write_bytes(checksum)
    # Reproduce from trusted source. Never unpack or trust an incoming manifest.
    if (
        set(dest.iterdir()) != {archive, sidecar}
        or any(p.is_symlink() or not p.is_file() for p in (archive, sidecar))
        or sidecar.read_bytes() != checksum
        or archive.read_bytes() != data
    ):
        raise ValueError("Kit does not match this source and provenance")
    return digest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "check"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        digest = package(REPO_ROOT, args.output, check=args.action == "check")
    except (OSError, ValueError, RuntimeError):
        safe_write_line(
            "ERROR: check source, version, offline links and kit directory. "
            "Build requires a new directory under target/.",
            stream=sys.stderr,
        )
        return 1
    safe_write_line(f"OK: {_ARCHIVE} SHA-256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
