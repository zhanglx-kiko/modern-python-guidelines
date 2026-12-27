"""Compliant foundational patterns for naming, modules, None checks, classes, and types.

Covers PY-NAM-001, PY-MOD-001, PY-MOD-002, PY-OBJ-002, PY-CLS-001, PY-CLS-002, and PY-TYP-002.
"""

from __future__ import annotations

import warnings
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Final, NamedTuple, Protocol, TypedDict

__all__ = [
    "DEFAULT_TIMEOUT_SECONDS",
    "FinalizedOrder",
    "MutableOrderDraft",
    "OrderSummaryDict",
    "PriceLookup",
    "SkuPriceQuote",
    "build_runtime_settings_lazy",
    "extract_positive_box_count",
    "fetch_order_legacy",
    "fetch_order_payload",
    "list_explicit_public_exports",
    "resolve_optional_limit",
    "resolve_patch_value",
    "summarize_order_value",
]

DEFAULT_TIMEOUT_SECONDS: Final[float] = 30.0


def fetch_order_payload(
    url: str,
    *,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
    bypass_cache: bool = False,
    max_retries: int = 3,
) -> dict[str, object]:
    """Build a normalized request descriptor with explicit units and keyword-only flags.

    Ref: PY-NAM-001. Requires keyword arguments for optional switches and carries
    explicit units (``timeout_seconds``) so callers cannot silently swap positional
    arguments or misread seconds as milliseconds.
    """
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")
    if max_retries < 0:
        raise ValueError("max_retries must be non-negative")
    return {
        "url": url,
        "timeout_seconds": timeout_seconds,
        "bypass_cache": bypass_cache,
        "max_retries": max_retries,
    }


def fetch_order_legacy(
    u: str,
    t: int = 30,
    f: bool = False,
    retry: int = 3,
) -> dict[str, object]:
    """Deprecated compatibility wrapper forwarding legacy positional callers."""
    warnings.warn(
        "fetch_order_legacy() is deprecated; call fetch_order_payload() "
        "with explicit keyword arguments",
        DeprecationWarning,
        stacklevel=2,
    )
    return fetch_order_payload(
        u,
        timeout_seconds=float(t),
        bypass_cache=f,
        max_retries=retry,
    )


def build_runtime_settings_lazy(
    env: Mapping[str, str],
) -> tuple[str, int]:
    """Read runtime settings lazily when explicitly invoked rather than at import time.

    Ref: PY-MOD-001. Importing this module performs zero file I/O, network calls,
    or environment mutations; callers inject ``env`` explicitly at startup or in tests.
    """
    region = env.get("APP_REGION", "cn-east").strip() or "cn-east"
    raw_workers = env.get("APP_MAX_WORKERS", "4").strip()
    workers = int(raw_workers)
    if workers < 1:
        raise ValueError("APP_MAX_WORKERS must be >= 1")
    return region, workers


def list_explicit_public_exports(
    module_globals: Mapping[str, object],
) -> tuple[str, ...]:
    """Return explicitly declared ``__all__`` exports from a public module namespace.

    Ref: PY-MOD-002. Public packages and re-exporting modules should declare
    ``__all__`` explicitly so callers and static checkers (mypy
    ``no_implicit_reexport``) know the intended public API surface without
    leaking imported helper modules or relying on wildcard imports.
    """
    raw_all = module_globals.get("__all__")
    if not isinstance(raw_all, (list, tuple)) or not all(
        isinstance(item, str) for item in raw_all
    ):
        raise ValueError("public module must declare __all__ as a sequence of strings")
    return tuple(raw_all)


def resolve_optional_limit(limit: int | None, *, default_limit: int = 100) -> int:
    """Resolve an optional numeric limit using explicit ``is None`` identity checks.

    Ref: PY-OBJ-002. Preserves an explicit ``0`` limit instead of misclassifying
    falsy ``0`` as omitted via ``limit or default_limit``.
    """
    if limit is None:
        return default_limit
    if type(limit) is not int or limit < 0:
        raise ValueError("limit must be a non-negative int")
    return limit


_MISSING = object()


def resolve_patch_value(
    payload: Mapping[str, object], field: str, current: object
) -> object:
    """PATCH semantics: omitted keeps current, explicit None clears. Ref: PY-OBJ-002.

    A private sentinel distinguishes "field not sent" from "field sent as
    null"; using None as the default would merge the two.
    """
    value = payload.get(field, _MISSING)
    if value is _MISSING:
        return current
    return value


@dataclass(frozen=True, slots=True)
class FinalizedOrder:
    """Immutable finalized order snapshot safe for sharing and hashing.

    Ref: PY-CLS-001. Uses an immutable ``tuple[str, ...]`` so neither top-level
    attributes nor nested tag elements can be mutated after creation.
    """

    order_id: str
    tags: tuple[str, ...] = ()


@dataclass(slots=True)
class MutableOrderDraft:
    """Editable order draft isolating mutable tag lists per instance via default_factory.

    Ref: PY-CLS-001. Never defines a mutable list as a shared class attribute.
    """

    order_id: str
    tags: list[str] = field(default_factory=list)


class SkuPriceQuote(NamedTuple):
    """Lightweight immutable tuple value carrier for positional unpacking and dict keys."""

    sku: str
    unit_price_cents: int


class OrderSummaryDict(TypedDict):
    """Typed dictionary shape for JSON-facing boundary adapters."""

    order_id: str
    total_cents: int


class PriceLookup(Protocol):
    """Structural protocol decoupling price calculation from concrete repositories."""

    def get_unit_price_cents(self, sku: str) -> int: ...


def summarize_order_value(
    order_id: str,
    quantities: Mapping[str, int],
    lookup: PriceLookup,
) -> OrderSummaryDict:
    """Compute an order summary using Protocol decoupling and TypedDict boundary shape.

    Ref: PY-CLS-002. Demonstrates choosing lightweight ``Protocol`` + ``TypedDict``
    + ``NamedTuple`` / ``dataclass`` by role rather than creating Java-style
    inheritance hierarchies.
    """
    total_cents = 0
    for sku, qty in quantities.items():
        if qty < 0:
            raise ValueError(f"negative quantity for {sku!r}")
        quote = SkuPriceQuote(
            sku=sku, unit_price_cents=lookup.get_unit_price_cents(sku)
        )
        total_cents += quote.unit_price_cents * qty
    return {"order_id": order_id, "total_cents": total_cents}


def extract_positive_box_count(payload: object) -> int:
    """Narrow an unknown ``object`` payload explicitly instead of letting ``Any`` leak.

    Ref: PY-TYP-002. Accepting ``object`` forces explicit runtime narrowing of
    container shape and value type (rejecting ``bool`` as well as strings/floats)
    before handing a strict ``int`` to internal business logic.
    """
    if not isinstance(payload, Mapping):
        raise ValueError("payload must be a mapping")
    raw_boxes: object = payload.get("boxes")
    if type(raw_boxes) is not int or raw_boxes < 1:
        raise ValueError("boxes must be a strict positive int")
    return raw_boxes
