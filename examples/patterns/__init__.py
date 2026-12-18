"""Runnable compliant samples for Stage 2 handbook rules."""

from __future__ import annotations

from .async_cancellation import ResourceTracker, run_cancellable_batch_step
from .core_patterns import (
    OrderDraft,
    OrderLine,
    ReplenishmentParseError,
    build_sku_dispatchers,
    build_sku_dispatchers_with_partial,
    clone_order_draft_isolated,
    count_and_collect_valid_skus,
    format_sku_dispatch,
    make_sku_dispatcher,
    parse_order_payload_strict,
)
from .sqlite_transactions import (
    OrderLineInput,
    init_order_schema,
    read_persisted_order_snapshot,
    save_replenishment_order_atomic,
)

__all__ = [
    "OrderDraft",
    "OrderLine",
    "OrderLineInput",
    "ReplenishmentParseError",
    "ResourceTracker",
    "build_sku_dispatchers",
    "build_sku_dispatchers_with_partial",
    "clone_order_draft_isolated",
    "count_and_collect_valid_skus",
    "format_sku_dispatch",
    "init_order_schema",
    "make_sku_dispatcher",
    "parse_order_payload_strict",
    "read_persisted_order_snapshot",
    "run_cancellable_batch_step",
    "save_replenishment_order_atomic",
]
