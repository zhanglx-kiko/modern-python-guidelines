"""Intentional Ruff E722 violation fixture for PY-EXC-002."""

from __future__ import annotations


def parse_boxes_bare_except_violation(raw: str) -> int:
    """Intentional violation of PY-EXC-002: bare ``except:`` catches BaseException."""
    try:
        return int(raw)
    except:
        return 0
