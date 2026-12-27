"""Extract one rule's formal clause and exceptions from the offline kit."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

_RULE_ID_RE = re.compile(r"PY-[A-Z]+-[0-9]{3}")
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_SECTIONS = ("规则正文", "适用边界与例外")


def _rule_path(root: Path, rule_id: str) -> Path:
    if _RULE_ID_RE.fullmatch(rule_id) is None:
        raise ValueError("invalid rule ID")
    path = root / "handbook" / "rules" / f"{rule_id}.md"
    if not path.is_file():
        raise FileNotFoundError(path)
    return path


def _section(text: str, title: str) -> str:
    lines = text.splitlines()
    marker = f"## {title}"
    try:
        start = next(
            index for index, line in enumerate(lines) if line.strip() == marker
        )
    except StopIteration as exc:
        raise ValueError(f"missing section: {title}") from exc
    end = len(lines)
    for index in range(start + 1, len(lines)):
        match = _HEADING_RE.match(lines[index])
        if match and len(match.group(1)) <= 2:
            end = index
            break
    return "\n".join(lines[start:end]).strip()


def extract_rule(root: Path, rule_id: str) -> str:
    """Return only the formal clause and exceptions for one rule."""
    path = _rule_path(root.resolve(), rule_id)
    text = path.read_text(encoding="utf-8")
    sections = [_section(text, title) for title in _SECTIONS]
    return f"# {rule_id}\n\n" + "\n\n".join(sections) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rule_id")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        sys.stdout.buffer.write(extract_rule(args.root, args.rule_id).encode("utf-8"))
    except FileNotFoundError:
        print(f"ERROR: unknown rule ID: {args.rule_id}", file=sys.stderr)
        return 2
    except ValueError:
        print(
            f"ERROR: invalid rule ID: {args.rule_id!r} (expected e.g. PY-FUN-001)",
            file=sys.stderr,
        )
        return 2
    except OSError:
        print("ERROR: handbook rule source is unreadable", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
