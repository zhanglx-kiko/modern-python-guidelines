"""Intentional Ruff E711 violation fixture for PY-OBJ-002."""

from __future__ import annotations


def is_missing_sku_violation(sku: str | None) -> bool:
    """Intentional violation of PY-OBJ-002: uses ``== None`` instead of ``is None``."""
    return sku == None
