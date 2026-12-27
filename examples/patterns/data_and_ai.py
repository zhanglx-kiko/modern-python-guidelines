"""Compliant bounded streaming, cache lifecycle, and offline AI validation patterns.

Covers PY-MEM-001 (A5) and PY-LLM-001 (B6).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from functools import cached_property
from itertools import islice
from pathlib import Path
from typing import Literal, TypeVar

from examples.patterns.sqlite_transactions import (
    IdempotentOrderResult,
    OrderLineInput,
    submit_order_idempotent_sqlite,
)
from examples.replenishment.importer import (
    ImportErrorCode,
    ImportErrorRecord,
    ReplenishmentRecord,
    parse_replenishment_line,
    validate_boxes,
    validate_sku,
)

T = TypeVar("T")


def iter_batches(items: Iterable[T], batch_size: int) -> Iterator[tuple[T, ...]]:
    """Yield fixed-size tuples lazily in Python 3.11+ without materializing all items.

    Ref: PY-MEM-001. Keeps at most ``batch_size`` items buffered at once; works
    across Python 3.11–3.15 without requiring Python 3.12's ``itertools.batched``.
    """
    if batch_size < 1:
        raise ValueError("batch_size must be >= 1")
    iterator = iter(items)
    while batch := tuple(islice(iterator, batch_size)):
        yield batch


@dataclass(frozen=True, slots=True)
class StreamingBatchSummary:
    """Compact constant-memory summary produced by ``stream_replenishment_bounded``."""

    total_lines_read: int
    succeeded_count: int
    failed_count: int
    blank_lines_skipped: int
    batches_emitted: int
    peak_batch_records: int


def stream_replenishment_bounded(
    lines: Iterable[str],
    *,
    batch_size: int,
    on_batch: Callable[[tuple[ReplenishmentRecord, ...]], None],
    on_error: Callable[[ImportErrorRecord], None],
) -> StreamingBatchSummary:
    """Stream replenishment JSONL lines with O(batch_size) record buffering.

    Ref: PY-MEM-001. Unlike ``import_replenishment_lines`` (which accumulates all
    ``records`` and ``errors`` in memory to produce the full CLI JSON summary),
    this streaming pipeline flushes each bounded batch of valid records to
    ``on_batch`` and dispatches each error immediately to ``on_error`` so
    in-process buffer size stays bounded by ``batch_size`` (plus single-line size).
    """
    if batch_size < 1:
        raise ValueError("batch_size must be >= 1")

    total_lines = 0
    succeeded = 0
    failed = 0
    blanks = 0
    batches_emitted = 0
    peak_batch = 0
    current_batch: list[ReplenishmentRecord] = []

    for line_number, raw_line in enumerate(lines, start=1):
        total_lines += 1
        outcome = parse_replenishment_line(line_number, raw_line)
        if outcome is None:
            blanks += 1
            continue
        if isinstance(outcome, ReplenishmentRecord):
            current_batch.append(outcome)
            succeeded += 1
            if len(current_batch) >= batch_size:
                if len(current_batch) > peak_batch:
                    peak_batch = len(current_batch)
                on_batch(tuple(current_batch))
                batches_emitted += 1
                current_batch.clear()
        else:
            failed += 1
            on_error(outcome)

    if current_batch:
        if len(current_batch) > peak_batch:
            peak_batch = len(current_batch)
        on_batch(tuple(current_batch))
        batches_emitted += 1
        current_batch.clear()

    return StreamingBatchSummary(
        total_lines_read=total_lines,
        succeeded_count=succeeded,
        failed_count=failed,
        blank_lines_skipped=blanks,
        batches_emitted=batches_emitted,
        peak_batch_records=peak_batch,
    )


class CachedOrderStats:
    """Instance using ``@cached_property`` (requires writable instance ``__dict__``).

    Ref: PY-MEM-001. Stores the cached result on the instance itself so the entry
    is collected automatically when the instance is garbage-collected, unlike a
    class-level ``lru_cache`` holding strong references to ``self`` until evicted
    or cleared. Note that classes defining ``__slots__`` without ``__dict__``
    cannot use ``@cached_property``.
    """

    def __init__(self, boxes_per_line: tuple[int, ...]) -> None:
        self.boxes_per_line = boxes_per_line
        self.compute_calls = 0

    @cached_property
    def total_boxes(self) -> int:
        self.compute_calls += 1
        return sum(self.boxes_per_line)


@dataclass(frozen=True, slots=True)
class AiExtractionReport:
    """Auditable offline AI extraction outcome enforcing candidate count conservation."""

    total_candidates: int
    valid: tuple[ReplenishmentRecord, ...]
    rejected: tuple[ImportErrorRecord, ...]
    explicitly_skipped: int
    requires_human_confirmation: bool


def process_ai_extraction_candidates(
    candidates: Iterable[str],
    *,
    allowed_skus: AbstractSet[str],
    blank_policy: Literal["reject", "skip"] = "reject",
    high_risk_write_threshold_boxes: int = 100,
) -> AiExtractionReport:
    """Validate untrusted AI-generated JSON candidates with count conservation and gates.

    Ref: PY-LLM-001 (B6).
    - Reuses ``parse_replenishment_line`` for strict JSON & type/range validation.
    - Handles blank candidates explicitly via ``blank_policy`` (never silently
      dropping candidates: ``total_candidates == len(valid) + len(rejected) + explicitly_skipped``).
    - Verifies SKU membership against authoritative ``allowed_skus`` because
      structural JSON validity alone does not prove a SKU exists or is authorized.
    - Flags ``requires_human_confirmation`` when the total boxes across all
      accepted candidates meets or exceeds
      ``high_risk_write_threshold_boxes``, so splitting one large write
      into many small candidates cannot dodge the gate.
    """
    allowed_obj: object = allowed_skus
    if isinstance(allowed_obj, (str, bytes, bytearray)):
        raise TypeError("allowed_skus must be a set of SKUs, not a string")
    if blank_policy not in ("reject", "skip"):
        raise ValueError("invalid blank policy")
    if (
        type(high_risk_write_threshold_boxes) is not int
        or high_risk_write_threshold_boxes < 1
    ):
        raise ValueError("invalid confirmation threshold")
    total = 0
    valid: list[ReplenishmentRecord] = []
    rejected: list[ImportErrorRecord] = []
    skipped = 0

    for idx, candidate_line in enumerate(candidates, start=1):
        total += 1
        outcome = parse_replenishment_line(idx, candidate_line)
        if outcome is None:
            if blank_policy == "skip":
                skipped += 1
            else:
                rejected.append(
                    ImportErrorRecord(
                        line_number=idx,
                        code=ImportErrorCode.INVALID_RECORD,
                        detail="blank AI candidate rejected under strict blank_policy",
                    )
                )
            continue

        if isinstance(outcome, ImportErrorRecord):
            rejected.append(outcome)
            continue

        if outcome.sku not in allowed_skus:
            rejected.append(
                ImportErrorRecord(
                    line_number=idx,
                    code=ImportErrorCode.INVALID_SKU,
                    detail="unknown or unauthorized sku",
                )
            )
            continue

        valid.append(outcome)

    needs_human = sum(rec.boxes for rec in valid) >= high_risk_write_threshold_boxes
    return AiExtractionReport(
        total_candidates=total,
        valid=tuple(valid),
        rejected=tuple(rejected),
        explicitly_skipped=skipped,
        requires_human_confirmation=needs_human,
    )


@dataclass(frozen=True, slots=True)
class ReviewRequest:
    """Immutable preview shown to a human, including scope and rejected rows."""

    store: str
    order_no: str
    report: AiExtractionReport


def submit_reviewed_extraction(
    db_path: Path,
    request: ReviewRequest,
    *,
    current_store: str,
    actor: str,
    reviewers: AbstractSet[str],
    allowed_skus: AbstractSet[str],
    approved: ReviewRequest | None,
) -> IdempotentOrderResult:
    """Offline example. One database per store, every order needs manual approval.

    The trusted application supplies the current identity, permissions, preview
    and human decision. Never populate these from the model or request body.
    Only complete, validated batches are eligible. Revalidate before insertion.
    """
    allowed_obj: object = allowed_skus
    reviewers_obj: object = reviewers
    if isinstance(allowed_obj, (str, bytes, bytearray)) or isinstance(
        reviewers_obj, (str, bytes, bytearray)
    ):
        raise TypeError("allowed_skus and reviewers must be sets, not strings")
    report = request.report
    if (
        not actor.strip()
        or actor not in reviewers
        or not current_store.strip()
        or current_store != request.store
        or approved is None
        or approved != request
    ):
        raise PermissionError("missing or stale approval")
    if (
        not request.order_no.strip()
        or not report.valid
        or report.rejected
        or report.explicitly_skipped
        or report.total_candidates != len(report.valid)
    ):
        raise ValueError("incomplete extraction")
    lines: list[OrderLineInput] = []
    for row in report.valid:
        if row.sku not in allowed_skus:
            raise PermissionError("SKU no longer allowed")
        lines.append(OrderLineInput(validate_sku(row.sku), validate_boxes(row.boxes)))
    return submit_order_idempotent_sqlite(db_path, request.order_no, actor, lines)
