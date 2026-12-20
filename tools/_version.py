"""Handbook identity, independent of Python targets and private package versions."""

from __future__ import annotations

import re
from pathlib import Path

UNRELEASED = "Unreleased"
_PART = r"(?:0|[1-9][0-9]*)"
_VERSION = re.compile(rf"(?:{UNRELEASED}|{_PART}\.{_PART}\.{_PART})\n")


def read_handbook_version(root: Path) -> str:
    """Accept exactly one ASCII label with a final LF, never a Git ref or path."""
    try:
        raw = (root / "HANDBOOK_VERSION").read_bytes().decode("ascii")
    except (OSError, UnicodeError):
        raise ValueError("Missing or unreadable HANDBOOK_VERSION") from None
    if not _VERSION.fullmatch(raw):
        raise ValueError("Invalid HANDBOOK_VERSION: expected Unreleased or X.Y.Z + LF")
    return raw.removesuffix("\n")


def render_version_line(text: str, version: str, filename: str) -> str:
    """Update only the single version line, leaving user prose and history intact."""
    marker = "<!-- handbook-version -->"
    label = (
        "Handbook version" if filename in {"README_EN.md", "SKILL.md"} else "手册版本"
    )
    pattern = rf"(?m)^{marker}\n\*\*{label}\*\* `[^`\n]*`$"
    updated, count = re.subn(pattern, f"{marker}\n**{label}** `{version}`", text)
    if count != 1 or text.count(marker) != 1:
        raise ValueError(f"{filename}: expected one marked handbook version")
    return updated
