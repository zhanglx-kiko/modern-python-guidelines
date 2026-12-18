"""Intentional strict-config fixture for mypy no-untyped-def verification."""

from __future__ import annotations


def calculate_units_untyped(boxes):
    """Omit type annotations to prove pyproject.toml strict mypy config is active."""
    return boxes * 2
