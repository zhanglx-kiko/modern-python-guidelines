"""Compliant exception-narrowing, resource-ownership, and UTF-8 I/O patterns.

Covers PY-EXC-002, PY-RES-001, and PY-FIO-001.
"""

from __future__ import annotations

import os
import tempfile
from contextlib import ExitStack
from pathlib import Path
from typing import TextIO


def parse_box_count_safe_errors(raw: str) -> int | None:
    """Parse an integer string while narrowing ``except`` strictly to ``ValueError``.

    Ref: PY-EXC-002. Never uses a bare ``except:`` or ``except BaseException:``,
    so system control signals (``KeyboardInterrupt``, ``SystemExit``,
    ``asyncio.CancelledError``) and unexpected bugs propagate untouched.
    """
    try:
        parsed = int(raw.strip())
    except ValueError:
        return None
    return parsed if parsed >= 1 else None


def count_non_empty_lines_owned(source: Path | TextIO) -> int:
    """Count non-empty lines while respecting strict resource ownership boundaries.

    Ref: PY-RES-001. When given a ``Path``, opens the file with explicit UTF-8
    encoding and guarantees closure via ``ExitStack`` even if an error is raised
    mid-stream. When given an already-open ``TextIO``, borrows it without closing
    the caller's stream.
    """
    with ExitStack() as stack:
        if isinstance(source, Path):
            stream: TextIO = stack.enter_context(source.open("r", encoding="utf-8"))
        else:
            stream = source

        count = 0
        for line in stream:
            stripped = line.strip()
            if stripped == "CORRUPT_TRIGGER":
                raise ValueError("corrupt sentinel encountered")
            if stripped:
                count += 1
        return count


def read_utf8_lines_strict(path: Path) -> list[str]:
    """Read lines with explicit UTF-8 encoding, rejecting invalid byte sequences.

    Ref: PY-FIO-001. Never relies on platform locale defaults (which are GBK on
    Chinese Windows in Python 3.11–3.14) and never suppresses decode errors via
    ``errors="ignore"``.
    """
    with path.open("r", encoding="utf-8") as handle:
        return [line.rstrip("\r\n") for line in handle]


def write_text_atomic_utf8(target: Path, content: str) -> None:
    """Write UTF-8 LF text via a same-directory temporary file and ``os.replace``.

    Ref: PY-FIO-001. Writes and flushes into a sibling temporary file in
    ``target.parent`` before closing and calling ``os.replace`` so an interrupted
    write does not leave a truncated file at ``target`` (note: on Windows,
    replacing fails with ``PermissionError`` if another process holds an exclusive
    open handle to ``target``).
    """
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, raw_tmp = tempfile.mkstemp(
        dir=str(target.parent),
        prefix=f".{target.name}.",
        suffix=".tmp",
    )
    tmp_path = Path(raw_tmp)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(normalized)
            handle.flush()
        os.replace(tmp_path, target)
    except BaseException:
        if tmp_path.exists():
            tmp_path.unlink()
        raise
