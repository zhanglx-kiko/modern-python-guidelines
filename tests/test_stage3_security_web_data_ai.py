"""Behavioral tests for Stage 3 security, web HTTP, streaming/cache, AI, and engineering rules.

Covers PY-SEC-001 (A2), PY-WEB-001 (A6), PY-MEM-001 (A5), PY-LLM-001 (B6),
PY-ARC-001, PY-PKG-001, PY-TST-001, and PY-AGT-001.
"""

from __future__ import annotations

import functools
import gc
import traceback
import weakref

import pytest

from examples.patterns.data_and_ai import (
    CachedOrderStats,
    iter_batches,
    process_ai_extraction_candidates,
    stream_replenishment_bounded,
)
from examples.patterns.engineering_contracts import (
    GateExecutionEvidence,
    audit_library_pyproject_metadata,
    build_verification_evidence_summary,
    verify_test_gate_evidence,
)
from examples.patterns.security_and_web import (
    ConfigValidationError,
    OrderResourceState,
    OrderUpdateRequest,
    evaluate_order_update_request,
    format_public_config_error,
    load_service_config,
)
from examples.replenishment.importer import (
    ImportErrorCode,
    ImportErrorRecord,
    ReplenishmentRecord,
    import_replenishment_lines,
)
from fixtures.counterexamples.stage3_patterns import (
    accept_arbitrary_library_upper_cap,
    accumulate_all_lines_in_memory,
    agent_infers_untested_minors_bug,
    audit_exit_code_only_false_green,
    evaluate_if_match_returns_409_bug,
    load_service_config_leaking_cause,
    monolithic_import_prints_directly,
    process_ai_candidates_drops_blanks_bug,
)


def test_py_sec_001_a2_config_redaction_and_from_none_boundary() -> None:
    """PY-SEC-001 & A2: Compliant config hides fictional secret in str, traceback, repr, and public log."""
    fictional_marker = "FICTIONAL_SECRET_MARKER_XYZ987"
    cfg = load_service_config(
        {
            "APP_API_BASE_URL": "https://api.example.invalid",
            "APP_API_TOKEN": fictional_marker,
            "APP_TIMEOUT_SECONDS": "12.5",
        }
    )
    assert cfg.api_token == fictional_marker
    assert fictional_marker not in repr(cfg)

    bad_env = {
        "APP_API_BASE_URL": "https://api.example.invalid",
        "APP_API_TOKEN": fictional_marker,
        "APP_TIMEOUT_SECONDS": f"bad-{fictional_marker}",
    }
    with pytest.raises(ConfigValidationError) as compliant_exc:
        load_service_config(bad_env)

    err = compliant_exc.value
    formatted_tb = "".join(traceback.format_exception(err))
    public_log = format_public_config_error(err)
    assert "APP_TIMEOUT_SECONDS" in str(err)
    assert "APP_TIMEOUT_SECONDS" in public_log
    assert fictional_marker not in str(err)
    assert fictional_marker not in formatted_tb
    assert fictional_marker not in public_log
    # A2 nuance: `from None` suppresses default formatting, while __context__ remains attached
    assert err.__suppress_context__ is True
    assert isinstance(err.__context__, ValueError)

    # Counterexample using `from exc` leaks the fictional secret inside formatted traceback!
    with pytest.raises(ConfigValidationError) as leaky_exc:
        load_service_config_leaking_cause(bad_env)
    leaky_tb = "".join(traceback.format_exception(leaky_exc.value))
    assert fictional_marker not in str(leaky_exc.value)
    assert fictional_marker in leaky_tb


def test_py_web_001_a6_if_match_412_vs_already_succeeded_vs_business_409() -> None:
    """PY-WEB-001 & A6: RFC 9110 If-Match returns 412 (except already-succeeded 200), business conflicts return 409."""
    current = OrderResourceState(
        order_no="ORD-2026-100",
        etag='"v2"',
        version=2,
        boxes=5,
        last_idempotency_key="idem-req-2",
        last_idempotency_boxes=5,
    )

    # 1. Stale If-Match ETag -> 412 Precondition Failed, zero writes
    stale_etag = evaluate_order_update_request(
        current, OrderUpdateRequest(new_boxes=8, if_match='"v1"')
    )
    assert stale_etag.status_code == 412
    assert stale_etag.should_write is False

    # 2. RFC 9110 §13.1.1 exception: stale If-Match on already-succeeded idempotent replay -> 200, zero writes
    already_done = evaluate_order_update_request(
        current,
        OrderUpdateRequest(
            new_boxes=5,
            if_match='"v1"',
            idempotency_key="idem-req-2",
        ),
    )
    assert already_done.status_code == 200
    assert already_done.should_write is False

    # 3. Same Idempotency-Key with DIFFERENT payload -> 409 Conflict, zero writes
    mismatch = evaluate_order_update_request(
        current,
        OrderUpdateRequest(
            new_boxes=9,
            if_match='"v2"',
            idempotency_key="idem-req-2",
        ),
    )
    assert mismatch.status_code == 409
    assert mismatch.should_write is False
    assert mismatch.error_code == "idempotency_key_payload_mismatch"

    # 4. Business body version conflict (without If-Match) -> 409 Conflict, zero writes
    body_conflict = evaluate_order_update_request(
        current,
        OrderUpdateRequest(new_boxes=8, expected_version=1),
    )
    assert body_conflict.status_code == 409
    assert body_conflict.should_write is False

    # 5. Matching If-Match & version -> 200 OK, write permitted
    ok_update = evaluate_order_update_request(
        current,
        OrderUpdateRequest(
            new_boxes=8,
            if_match='"v2"',
            expected_version=2,
            idempotency_key="idem-req-3",
        ),
    )
    assert ok_update.status_code == 200
    assert ok_update.should_write is True

    # Counterexample wrongly maps failed If-Match to 409
    assert (
        evaluate_if_match_returns_409_bug(
            current, OrderUpdateRequest(new_boxes=8, if_match='"v1"')
        )
        == 409
    )


def test_py_mem_001_a5_bounded_streaming_and_cache_lifecycle() -> None:
    """PY-MEM-001 & A5: Bounded batch streaming vs O(N) report accumulation, plus lru_cache & cached_property."""
    assert list(iter_batches(range(5), 2)) == [(0, 1), (2, 3), (4,)]

    def _alternating_stream(pair_count: int) -> list[str]:
        rows: list[str] = []
        for idx in range(pair_count):
            rows.append(f'{{"sku":"SKU-{idx}","boxes":2}}')
            rows.append(f'{{"sku":"BAD-{idx}","boxes":true}}')
        return rows

    lines_100 = _alternating_stream(50)
    # Full importer retains all 50 valid and 50 error objects linearly (documented O(N) CLI contract)
    full_report = import_replenishment_lines(lines_100)
    assert full_report.succeeded_count == 50
    assert full_report.failed_count == 50

    acc_recs, acc_errs = accumulate_all_lines_in_memory(lines_100)
    assert len(acc_recs) == 50 and len(acc_errs) == 50

    # Bounded streaming flushes batches of at most 16 records without retaining all rows
    batch_sizes: list[int] = []
    error_count = 0

    def _on_batch(batch: tuple[ReplenishmentRecord, ...]) -> None:
        batch_sizes.append(len(batch))

    def _on_error(err: ImportErrorRecord) -> None:
        nonlocal error_count
        del err
        error_count += 1

    summary = stream_replenishment_bounded(
        lines_100,
        batch_size=16,
        on_batch=_on_batch,
        on_error=_on_error,
    )
    assert summary.total_lines_read == 100
    assert summary.succeeded_count == 50
    assert summary.failed_count == 50
    assert summary.peak_batch_records == 16
    assert batch_sizes == [16, 16, 16, 2]
    assert error_count == 50

    # A5 lru_cache eviction lifecycle: strong ref retained while in cache, collected after eviction
    class _CachedHolder:
        @functools.lru_cache(maxsize=1)
        def compute(self, x: int) -> int:
            return x * 2

    holder_a = _CachedHolder()
    ref_a = weakref.ref(holder_a)
    assert holder_a.compute(3) == 6
    del holder_a
    gc.collect()
    assert ref_a() is not None  # Retained by cache entry

    holder_b = _CachedHolder()
    assert holder_b.compute(4) == 8  # Evicts holder_a entry (maxsize=1)
    gc.collect()
    assert ref_a() is None  # Reclaimed cleanly once evicted!
    _CachedHolder.compute.cache_clear()

    # A5 cached_property stores on instance __dict__ and requires writable __dict__ (incompatible with plain __slots__)
    stats = CachedOrderStats((2, 3, 5))
    assert stats.total_boxes == 10
    assert stats.total_boxes == 10
    assert stats.compute_calls == 1

    class _SlottedBad:
        __slots__ = ("value",)

        def __init__(self, value: int) -> None:
            self.value = value

        @functools.cached_property
        def doubled(self) -> int:
            return self.value * 2

    with pytest.raises(TypeError, match="__dict__"):
        _ = _SlottedBad(3).doubled


def test_py_llm_001_b6_candidate_conservation_sku_allowlist_and_approval_gate() -> None:
    """PY-LLM-001 & B6: Candidate count is conserved, unknown SKUs rejected, high-risk writes require approval."""
    candidates = [
        '{"sku":"A001","boxes":3}',
        "",
        "   ",
        '{"sku":"B002","boxes":true}',
        '{"sku":"UNLISTED-999","boxes":5}',
        '{"sku":"C003","boxes":150}',
    ]
    allowed = {"A001", "B002", "C003"}

    # Strict reject blank policy
    rep_reject = process_ai_extraction_candidates(
        candidates,
        allowed_skus=allowed,
        blank_policy="reject",
        high_risk_write_threshold_boxes=100,
    )
    assert rep_reject.total_candidates == 6
    assert len(rep_reject.valid) == 2
    assert len(rep_reject.rejected) == 4
    assert rep_reject.explicitly_skipped == 0
    assert (
        len(rep_reject.valid) + len(rep_reject.rejected) + rep_reject.explicitly_skipped
        == rep_reject.total_candidates
    )
    assert rep_reject.requires_human_confirmation is True
    assert any(
        err.code is ImportErrorCode.INVALID_SKU
        and err.line_number == 5
        and err.detail == "unknown or unauthorized sku"
        for err in rep_reject.rejected
    )

    assert "UNLISTED-999" not in repr(rep_reject.rejected)

    # Explicit skip blank policy still conserves total count!
    rep_skip = process_ai_extraction_candidates(
        candidates,
        allowed_skus=allowed,
        blank_policy="skip",
        high_risk_write_threshold_boxes=200,
    )
    assert len(rep_skip.valid) == 2
    assert len(rep_skip.rejected) == 2
    assert rep_skip.explicitly_skipped == 2
    assert (
        len(rep_skip.valid) + len(rep_skip.rejected) + rep_skip.explicitly_skipped
        == rep_skip.total_candidates
    )
    assert rep_skip.requires_human_confirmation is False

    # Splitting one large write into small candidates cannot dodge the gate:
    # the threshold applies to the total across valid candidates.
    split = process_ai_extraction_candidates(
        ['{"sku":"A001","boxes":60}', '{"sku":"A001","boxes":40}'],
        allowed_skus=allowed,
        high_risk_write_threshold_boxes=100,
    )
    assert split.requires_human_confirmation is True
    under = process_ai_extraction_candidates(
        ['{"sku":"A001","boxes":60}', '{"sku":"A001","boxes":39}'],
        allowed_skus=allowed,
        high_risk_write_threshold_boxes=100,
    )
    assert under.requires_human_confirmation is False
    # A bare string is not an allowlist (substring membership would pass).
    for bad_allowed in ("A001", b"A001"):
        with pytest.raises(TypeError):
            process_ai_extraction_candidates(
                ['{"sku":"A001","boxes":1}'],
                allowed_skus=bad_allowed,  # type: ignore[arg-type]
            )

    # Counterexample silently drops the 2 blanks AND accepts UNLISTED-999!
    bad_valid, bad_rejected = process_ai_candidates_drops_blanks_bug(candidates)
    assert len(bad_valid) + len(bad_rejected) == 4  # Lost 2 blank candidates!
    assert any(rec.sku == "UNLISTED-999" for rec in bad_valid)


def test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts() -> None:
    """Verify PY-ARC-001, PY-PKG-001, PY-TST-001, and PY-AGT-001 contracts."""
    # PY-ARC-001: Library returns structured data vs monolithic formatted text
    lines = ['{"sku":"A001","boxes":3}', '{"sku":"B002","boxes":0}']
    structured = import_replenishment_lines(lines)
    assert structured.succeeded_count == 1 and structured.failed_count == 1
    assert monolithic_import_prints_directly(lines) == [
        "OK A001 6",
        "ERR 2 invalid_boxes",
    ]

    # PY-PKG-001: Public library metadata audit
    good_lib = (
        '[project]\nname = "demo-sdk"\nrequires-python = ">=3.11"\n'
        'license = "Apache-2.0"\ndependencies = ["httpx>=0.27"]\n'
    )
    bad_lib = (
        '[project]\nname = "demo-sdk"\nrequires-python = ">=3.11,<3.15"\n'
        'dependencies = ["httpx==0.27.0"]\n'
    )
    assert audit_library_pyproject_metadata(good_lib) == []
    issues = audit_library_pyproject_metadata(bad_lib)
    assert len(issues) == 3
    assert accept_arbitrary_library_upper_cap(">=3.11,<3.15") is True

    # PY-TST-001: Execution evidence rejects collect-only and skips even on exit_code=0
    assert (
        verify_test_gate_evidence(
            GateExecutionEvidence(
                exit_code=0,
                collected_count=10,
                executed_count=10,
                passed_count=10,
                failed_count=0,
                skipped_count=0,
                deselected_count=0,
            )
        )
        == []
    )
    collect_only_errs = verify_test_gate_evidence(
        GateExecutionEvidence(
            exit_code=0,
            collected_count=10,
            executed_count=0,
            passed_count=0,
            failed_count=0,
            skipped_count=0,
            deselected_count=0,
        )
    )
    assert any("zero tests executed" in e for e in collect_only_errs)
    assert audit_exit_code_only_false_green(0, 0) is True

    # PY-AGT-001: Honest verified vs unverified boundary reporting
    rep = build_verification_evidence_summary(
        planned_minors=("3.11", "3.12", "3.13", "3.14", "3.15"),
        verified_interpreters=("3.11.18", "3.14.11", "3.15.3"),
        commands_executed=("python -m tools.verify --expected-python 3.14.11",),
    )
    assert rep.unverified_minors == ("3.12", "3.13")
    with pytest.raises(ValueError, match="pre-release"):
        build_verification_evidence_summary(
            planned_minors=("3.15",),
            verified_interpreters=("3.15.0rc2",),
            commands_executed=("python -m tools.verify",),
        )
    # Counterexample falsely claims 3.12/3.13 verified by interpolation
    assert agent_infers_untested_minors_bug(
        ("3.11", "3.12", "3.13", "3.14"), ("3.11", "3.14")
    ) == ("3.11", "3.12", "3.13", "3.14")


def test_py_web_001_strong_lists_and_zero_write_decisions() -> None:
    writes: list[int] = []

    def apply(
        etag: str,
        condition: str,
        boxes: int = 8,
        key: str | None = None,
        version: int | None = None,
    ) -> int:
        current = OrderResourceState("A", etag, 2, 5, "last", 5)
        decision = evaluate_order_update_request(
            current, OrderUpdateRequest(boxes, condition, version, key)
        )
        if decision.should_write:
            writes.append(boxes)
        return decision.status_code

    assert apply('W/"v2"', 'W/"v2"') == 412
    assert apply('W/"v2"', '"v2"') == 412
    assert apply('"v2"', 'W/"v2", "other"') == 412
    assert apply('"v2"', '"v1"', 5, "last") == 200
    assert apply('"v2"', "*", 5, "last") == 200
    assert apply('"v2"', "*", 8, "last") == 409
    assert apply('"v2"', "*", 8, None, 1) == 409
    for invalid in (
        "",
        " ",
        ",,",
        '* , "a"',
        '"v2", invalid',
        '"v2" "v3"',
        '"bad space"',
        '"open',
        'w/"v2"',
        '"v2"\r\n',
    ):
        assert apply('"v2"', invalid) == 400
    assert writes == []
    for etag, condition in [
        ('"v2"', " * "),
        ('"v2"', '"v1", \t"v2"'),
        ('"a,b"', 'W/"a,b", "a,b"'),
        ('""', ', "",'),
    ]:
        writes.clear()
        assert apply(etag, condition) == 200
        assert writes == [8]


def test_metadata_and_report_recognize_only_supported_evidence() -> None:
    def audit(floor: str, dependency: str) -> list[str]:
        return audit_library_pyproject_metadata(
            f'[project]\nlicense="MIT"\nrequires-python="{floor}"\ndependencies=["{dependency}"]'
        )

    assert any("lower" in issue for issue in audit("<4", "pkg"))
    assert audit(">=3.11", "some-lib>=1; sys_platform == 'win32'") == []
    assert any(
        "hard-pinned" in issue
        for issue in audit(">=3.11", "some-lib == 1.2; sys_platform == 'win32'")
    )
    assert audit(">=3.11", "pkg==2.*") == []
    assert any(
        "undetermined" in issue
        for issue in audit("not-a-version", "pkg @ https://example.invalid/lib")
    )
    for version, command in (
        ("3.15.3.extra", "run"),
        ("3.15.3", "  "),
        ("3.16.0", "run"),
        ("3.15.3+local", "run"),
        ("3.15", "run"),
    ):
        with pytest.raises(ValueError):
            build_verification_evidence_summary(
                planned_minors=["3.15"],
                verified_interpreters=[version],
                commands_executed=[command],
            )


def test_invalid_gate_counts_cannot_prove_success() -> None:
    for failed, skipped, deselected in (
        (-1, 0, 0),
        (0, -1, 0),
        (0, 0, -1),
        (False, 0, 0),
    ):
        assert verify_test_gate_evidence(
            GateExecutionEvidence(0, 1, 1, 1, failed, skipped, deselected)
        )
