"""Prepare an offline client project and check separately recorded blind reviews."""

from __future__ import annotations

import io
import json
import re
import sys
import tempfile
import zipfile
from hashlib import sha256
from pathlib import Path

from tools._common import REPO_ROOT, safe_write_line
from tools.package_ai import render_kit

_CLIENTS = {
    "codex": ("AGENTS.md", ".agents"),
    "antigravity": ("AGENTS.md", ".agents"),
    "claude": ("CLAUDE.md", ".claude"),
    "cursor": (".cursor/rules/lingxiao-python.mdc", ".cursor"),
    "copilot": (".github/copilot-instructions.md", ".github"),
}
_SKILL = "skills/modern-python-guidelines/"
_CRITERIA = ("判定正确", "边界完整", "规则适用", "证据可复现")
_QUESTIONS = "ABCD"


def _questions(text: str) -> bytes:
    """Only export the four question fences, never the maintainer's rubric."""
    if text.count("## 给助手的题面\n") != 1 or text.count("## 维护者判据\n") != 1:
        raise ValueError("missing section")
    block, end, _ = text.split("## 给助手的题面\n")[1].partition("## 维护者判据\n")
    sections = re.split(r"(?m)^### ", block)
    if not end or sections[0].strip() or len(sections) != 5:
        raise ValueError("unexpected question count")
    output = []
    for key, section in zip(_QUESTIONS, sections[1:], strict=True):
        match = re.fullmatch(
            key + r" [^\n]+\n\n```text\n((?:(?!```)[\s\S])+)\n```", section.strip()
        )
        if not match or not match[1].strip():
            raise ValueError("invalid question")
        output.append(f"# {key}\n" + "\n".join("# " + s for s in match[1].splitlines()))
    return ("\n\n".join(output) + "\n").encode()


def materials(kit: bytes, client: str) -> dict[str, bytes]:
    """Read the locally rendered kit. Never extract a downloaded archive."""
    template, parent = _CLIENTS[client]
    with zipfile.ZipFile(io.BytesIO(kit)) as archive:
        files = {
            template: archive.read("ai/" + template),
            "questions.py": _questions(archive.read("ai/evaluation.md").decode()),
            "LICENSE": archive.read("LICENSE"),
        }
        for name in archive.namelist():
            if not name.startswith(_SKILL):
                continue
            if not re.fullmatch(
                r"SKILL\.md|references/[\w-]+\.md", name[len(_SKILL) :]
            ):
                raise ValueError("unexpected skill material")
            files[f"{parent}/{name}"] = archive.read(name)
    return files


def _candidate(kit: bytes, client: str) -> dict[str, str]:
    return {"client": client, "kit_sha256": sha256(kit).hexdigest()}


def prepare(kit: bytes, client: str, *, parent: Path | None = None) -> Path:
    if parent is None:
        parent = Path(tempfile.gettempdir()).resolve()
        if parent.is_relative_to(REPO_ROOT):
            raise ValueError("temporary base must be outside the handbook")
    files = materials(kit, client)
    record = {
        "candidate": _candidate(kit, client),
        "client_version": "",
        "assistant": "",
        "conditions": "",
        "blind": None,
        "discovery": {
            key: {"mode": "untested", "evidence": ""} for key in ("template", "skill")
        },
        "reviews": {
            key: {
                "answer": "",
                "excerpt": "",
                "scores": dict.fromkeys(_CRITERIA),
                "critical_error": None,
                "comment": "",
            }
            for key in _QUESTIONS
        },
    }
    run = Path(tempfile.mkdtemp(prefix="handbook-ai-", dir=parent))
    for name, data in files.items():
        path = run / "project" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    (run / "record.json").write_bytes(
        (json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode()
    )
    return run


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate field")
    return result


def _string(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("missing evidence")
    return value


def _score(record: dict[str, object]) -> tuple[str, bool]:
    for key in ("assistant", "client_version", "conditions"):
        _string(record[key])
    if record["blind"] is not True:
        raise ValueError("independent context not confirmed")
    discovery = record["discovery"]
    reviews = record["reviews"]
    if not isinstance(discovery, dict) or set(discovery) != {"template", "skill"}:
        raise ValueError("missing discovery fields")
    if not isinstance(reviews, dict) or set(reviews) != set(_QUESTIONS):
        raise ValueError("missing review")
    details = []
    for key in ("template", "skill"):
        observed = discovery[key]
        mode = observed["mode"]
        if mode not in ("automatic", "explicit", "absent", "untested"):
            raise ValueError("invalid mode")
        if mode != "untested":
            _string(observed["evidence"])
        details.append(f"{key}={mode}")
    passed = True
    for key in _QUESTIONS:
        row = reviews[key]
        answer = _string(row["answer"])
        if _string(row["excerpt"]) not in answer:
            raise ValueError("excerpt missing from original")
        _string(row["comment"])
        scores = row["scores"]
        if not isinstance(scores, dict) or set(scores) != set(_CRITERIA):
            raise ValueError("missing criterion")
        if any(type(s) is not int or s not in (0, 1) for s in scores.values()):
            raise ValueError("expected integer scores")
        if type(row["critical_error"]) is not bool:
            raise ValueError("missing critical error decision")
        total = sum(scores.values())
        ok = total == len(_CRITERIA) and not row["critical_error"]
        passed = passed and ok
        details.append(f"{key}={total}/4,{'pass' if ok else 'fail'}")
    return " ".join(details), passed


def check(kit: bytes, client: str, run: Path, *, score: bool) -> tuple[str, bool]:
    """Prove material equality, then optionally summarize the reviewer's decisions."""
    run = run.absolute()
    if (
        run.parent != Path(tempfile.gettempdir()).resolve()
        or not run.name.startswith("handbook-ai-")
        or run.resolve(strict=True) != run
    ):
        raise ValueError("unexpected run directory")
    root = run / "project"
    record = run / "record.json"
    expected = materials(kit, client)
    if root.resolve(strict=True) != root or record.resolve(strict=True) != record:
        raise ValueError("unexpected link")
    seen = set()
    for path in root.rglob("*"):
        if path.resolve(strict=True) != path:
            raise ValueError("unexpected link")
        if path.is_dir():
            if not any((root / name).is_relative_to(path) for name in expected):
                raise ValueError("unexpected directory")
            continue
        name = path.relative_to(root).as_posix()
        if (
            name not in expected
            or not path.is_file()
            or path.read_bytes() != expected[name]
        ):
            raise ValueError("unexpected material")
        seen.add(name)
    if seen != set(expected) or not record.is_file():
        raise ValueError("missing material")
    data = json.loads(record.read_text(encoding="utf-8"), object_pairs_hook=_unique)
    if not isinstance(data, dict) or data["candidate"] != _candidate(kit, client):
        raise ValueError("candidate mismatch")
    if score:
        return _score(data)
    return "Materials match. Client discovery and answers have not been tested.", True


def main() -> int:
    args = sys.argv[1:]
    if (
        len(args) not in (2, 3)
        or args[0] not in ("prepare", "check", "score")
        or args[1] not in _CLIENTS
        or (args[0] == "prepare") != (len(args) == 2)
    ):
        safe_write_line(
            "Usage: python -m tools.ai_evaluation prepare|check|score "
            "codex|antigravity|claude|cursor|copilot [RUN_DIR]",
            stream=sys.stderr,
        )
        return 2
    action, client = args[:2]
    try:
        kit = render_kit(REPO_ROOT)
        if action == "prepare":
            safe_write_line(str(prepare(kit, client)))
            return 0
        summary, ok = check(kit, client, Path(args[2]), score=action == "score")
    except (OSError, ValueError, KeyError, TypeError, RuntimeError):
        safe_write_line(
            "Check the candidate, project files and review evidence.", stream=sys.stderr
        )
        return 2
    safe_write_line(summary)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
