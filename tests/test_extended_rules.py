"""Behavior tests for extended handbook rules."""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
import pickle
import random
import sqlite3
import subprocess
from datetime import UTC, datetime, timedelta, tzinfo
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from examples.patterns.extended_rules import (
    ClientPoolConfig,
    DeadlineExceededError,
    DiscountedPricer,
    DomainError,
    FakeClock,
    MoneyKey,
    PromptVersion,
    TransientError,
    build_echo_argv,
    can_checkout,
    clamp_page_size,
    cli_exit_code,
    diff_scope_ok,
    discount_cents,
    error_envelope,
    fetch_names_batched,
    fetch_with_deadline,
    find_user_name,
    fresh_cart,
    hash_password,
    hash_password_new_salt,
    insert_users_batched,
    is_expired,
    iter_lines_closing,
    level_for_outcome,
    log_order_done,
    make_bounded_queue,
    mask_secret,
    migration_plan,
    new_token,
    optional_feature_hint,
    paginate,
    parse_positive_int,
    parse_settings_json,
    resolve_under_root,
    serialize_user_v1,
    shared_status_label,
    status_label,
    time_call,
    to_shanghai_date,
    total_with_pricer,
    ttl_with_jitter,
    validate_rows,
    verify_password,
    write_text_atomic,
)
from fixtures.counterexamples.extended_rules import (
    CheckoutMockingInternalUnsafe,
    DeepPricerHierarchyUnsafe,
    MoneyKeyUnsafe,
    build_echo_command_unsafe,
    checkout_flag_unsafe,
    clamp_page_size_unsafe,
    cli_exit_code_unsafe,
    describe_secret_unsafe,
    diff_scope_ok_unsafe,
    discount_with_clock_unsafe,
    error_envelope_unsafe,
    fetch_names_n_plus_1_unsafe,
    fetch_no_deadline_unsafe,
    find_user_name_unsafe,
    hash_password_fast_unsafe,
    insert_users_one_by_one_unsafe,
    iter_lines_unclosed_unsafe,
    join_under_root_unsafe,
    level_for_outcome_unsafe,
    log_order_done_unsafe,
    make_unbounded_queue_unsafe,
    migration_plan_unsafe,
    optional_feature_hint_unsafe,
    paginate_unsafe,
    parse_positive_int_unsafe,
    parse_settings_pickle_unsafe,
    pool_config_unbounded_unsafe,
    prompt_config_unsafe,
    raise_bare_unsafe,
    serialize_user_unsafe,
    shared_cart_unsafe,
    status_label_local_import_unsafe,
    status_label_unsafe,
    sum_squares_slow_unsafe,
    to_new_york_date_fixed_offset_unsafe,
    ttl_fixed_unsafe,
    validate_rows_unsafe,
    write_text_direct_unsafe,
)

_PWNED: list[str] = []


def _mark_pwned(value: str) -> None:
    _PWNED.append(value)


def test_py_sec_002_parameterized_query_blocks_injection() -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE users (id TEXT, name TEXT)")
    conn.execute("INSERT INTO users VALUES ('1', 'alice')")
    payload = "1' OR '1'='1"
    assert find_user_name(conn, payload) is None
    assert find_user_name_unsafe(conn, payload) == "alice"
    assert find_user_name(conn, "1") == "alice"


def test_py_sec_003_argv_keeps_input_as_data() -> None:
    payload = "hi; rm -rf /"
    argv = build_echo_argv(payload)
    assert argv[-1] == payload
    done = subprocess.run(argv, capture_output=True, text=True, timeout=10)
    assert done.stdout.strip() == payload
    assert payload in build_echo_command_unsafe(payload)


def test_py_sec_004_json_parsing_rejects_code_payload() -> None:
    assert parse_settings_json(b'{"a": 1}') == {"a": 1}
    # Strict JSON: non-standard constants, duplicate keys, overflow floats.
    for raw in (
        b'{"a": NaN}',
        b'{"a": Infinity}',
        b'{"a": -Infinity}',
        b'{"a": 1, "a": 2}',
        b'{"a": {"b": 1, "b": 2}}',
        b'{"a": 1e999}',
        b"[1, 2]",
    ):
        with pytest.raises(ValueError):
            parse_settings_json(raw)
    _PWNED.clear()

    class Exploit:
        def __reduce__(self) -> tuple[object, tuple[str]]:
            return (_mark_pwned, ("pwned",))

    payload = pickle.dumps(Exploit())
    with pytest.raises(ValueError):
        parse_settings_json(payload)
    assert _PWNED == []  # feeding pickle to the JSON entry runs nothing
    parse_settings_pickle_unsafe(payload)
    assert _PWNED == ["pwned"]


def test_py_sec_005_traversal_rejected(tmp_path: Path) -> None:
    root = tmp_path / "data"
    root.mkdir()
    assert resolve_under_root(root, "a.txt") == (root / "a.txt").resolve()
    with pytest.raises(ValueError):
        resolve_under_root(root, "../secret.txt")
    escaped = join_under_root_unsafe(root, "../secret.txt").resolve()
    assert not escaped.is_relative_to(root.resolve())


def test_py_sec_006_password_hash_and_token() -> None:
    digest = hash_password("correct horse", b"salt-1234")
    assert digest == hash_password("correct horse", b"salt-1234")
    assert digest != hash_password("wrong", b"salt-1234")
    assert len(new_token()) >= 32
    salt, digest2 = hash_password_new_salt("correct horse")
    assert verify_password("correct horse", salt, digest2)
    assert not verify_password("wrong", salt, digest2)
    assert hash_password_fast_unsafe("x") == hash_password_fast_unsafe("x")
    with pytest.raises(ValueError):
        hash_password("", b"salt-1234")
    with pytest.raises(ValueError):
        hash_password("correct horse", b"")
    with pytest.raises(ValueError):
        hash_password_new_salt("")
    with pytest.raises(ValueError):
        verify_password("correct horse", b"", digest)


def test_py_log_001_template_keeps_fields(caplog: pytest.LogCaptureFixture) -> None:
    logger = logging.getLogger("py_log_001")
    with caplog.at_level(logging.INFO, logger="py_log_001"):
        log_order_done(logger, "A-1", 42)
        log_order_done_unsafe(logger, "A-1")
    record = caplog.records[0]
    assert record.order_id == "A-1"  # type: ignore[attr-defined]
    assert record.duration_ms == 42  # type: ignore[attr-defined]
    assert not hasattr(caplog.records[1], "order_id")


def test_py_log_002_masking_hides_secret() -> None:
    masked = mask_secret("sk-live-1234567890")
    assert "1234567890" not in masked
    assert "sk-live" not in masked
    assert "sk-l" not in masked  # not even a prefix fragment
    assert "7890" not in masked
    assert "sk-live" in describe_secret_unsafe("sk-live-1234567890")


def test_py_log_003_levels_by_actionability() -> None:
    assert level_for_outcome(recovered=True, needs_human=False) == logging.WARNING
    assert level_for_outcome(recovered=False, needs_human=True) == logging.ERROR
    assert level_for_outcome_unsafe(recovered=True, needs_human=False) == logging.ERROR


def test_py_tst_002_independent_state() -> None:
    first = fresh_cart()
    first.append("a")
    assert fresh_cart() == []
    shared = shared_cart_unsafe()
    try:
        shared.append("x")
        assert shared_cart_unsafe() == ["x"]
    finally:
        shared.clear()


@pytest.mark.parametrize(
    ("given", "expected"), [(1, 1), (50, 50), (100, 100), (101, 100)]
)
def test_py_tst_003_boundary_table(given: int, expected: int) -> None:
    assert clamp_page_size(given) == expected


@pytest.mark.parametrize("given", [0, -5, True, 1.5, float("nan")])
def test_py_tst_003_invalid_page_size_rejected(given: object) -> None:
    with pytest.raises(ValueError):
        clamp_page_size(given)  # type: ignore[arg-type]
    if isinstance(given, int) and not isinstance(given, bool):
        assert clamp_page_size_unsafe(given) == given  # unsafe lets it through


def test_py_tst_004_fake_clock_boundary() -> None:
    clock = FakeClock(100.0)
    assert not is_expired(clock, 105.0)
    clock.advance(4.0)
    assert not is_expired(clock, 105.0)
    clock.advance(1.0)
    assert is_expired(clock, 105.0)  # exactly at the deadline counts
    clock.advance(10.0)
    assert is_expired(clock, 105.0)
    # Counterexample: mocking the internal discount makes any result pass.
    checkout = CheckoutMockingInternalUnsafe()
    assert checkout.total_cents(1000) == 900
    assert checkout.total_as_mocked_in_test() == 1  # 1000 - mocked 999


def test_py_web_002_pagination_cap_and_cursor() -> None:
    data = [(f"2026-01-01T00:{i // 60:02d}:{i % 60:02d}", i) for i in range(250)]
    page, nxt = paginate(data, cursor=None, limit=10_000)
    assert len(page) == 100
    assert nxt == page[-1]
    page2, _ = paginate(data, cursor=nxt, limit=10)
    assert page2[0][1] == 100
    assert len(paginate_unsafe([row[1] for row in data], limit=10_000)) == 250
    for bad_limit in (0, -1, True, 1.5, float("nan")):
        with pytest.raises(ValueError):
            paginate(data, cursor=None, limit=bad_limit)  # type: ignore[arg-type]


def test_py_web_003_error_envelope_is_safe() -> None:
    body = error_envelope("ORDER_NOT_FOUND", "订单不存在", "req-1")
    assert body["code"] == "ORDER_NOT_FOUND"
    leaked = error_envelope_unsafe(RuntimeError("db at 10.0.0.9 failed"))
    assert "10.0.0.9" in leaked["error"]


def test_py_web_004_additive_fields_keep_compatibility() -> None:
    body = serialize_user_v1("u1", "alice")
    assert body["id"] == "u1"
    assert "id" not in serialize_user_unsafe("u1", "alice")


def test_py_dbt_003_batched_fetch() -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE users (id TEXT, name TEXT)")
    conn.executemany("INSERT INTO users VALUES (?, ?)", [("1", "a"), ("2", "b")])
    assert fetch_names_batched(conn, ["1", "2", "3"]) == {"1": "a", "2": "b"}
    assert fetch_names_batched(conn, []) == {}
    assert fetch_names_n_plus_1_unsafe(conn, ["1", "2"]) == {"1": "a", "2": "b"}


def test_py_dbt_004_expand_contract_order() -> None:
    plan = migration_plan()
    assert plan[0].startswith("add")
    assert any(step.startswith("drop") for step in plan)
    assert any("roll back" in step for step in plan)
    assert len(migration_plan_unsafe()) == 1


def test_py_dbt_005_ttl_jitter_spreads_expiry() -> None:
    values = {ttl_with_jitter(100, random.Random(seed)) for seed in range(20)}
    assert len(values) > 1
    # Jitter only shortens: never past the 100s freshness bound.
    assert all(80.0 <= v <= 100.0 for v in values)
    assert ttl_fixed_unsafe(100) == 100.0
    for bad_base in (0, -10, True):
        with pytest.raises(ValueError):
            ttl_with_jitter(bad_base, random.Random(0))


def test_py_cli_001_exit_code_classes() -> None:
    assert cli_exit_code(usage_error=False, failures=0) == 0
    assert cli_exit_code(usage_error=False, runtime_error=True) == 1
    assert cli_exit_code(usage_error=False, failures=3) == 3
    assert cli_exit_code(usage_error=True, failures=0) == 2
    assert cli_exit_code_unsafe(usage_error=True, failures=3) == 0
    # Usage error wins over the rest; partial failure never reuses 2.
    assert cli_exit_code(usage_error=True, runtime_error=True, failures=3) == 2


def test_py_cli_002_argument_validation() -> None:
    assert parse_positive_int("3") == 3
    with pytest.raises(argparse.ArgumentTypeError):
        parse_positive_int("0")
    assert parse_positive_int_unsafe("0") == 0


def test_py_per_001_measurement_harness() -> None:
    result, seconds = time_call(lambda: sum_squares_slow_unsafe(100))
    assert result == sum(i * i for i in range(100))
    assert seconds >= 0.0
    for bad_repeat in (0, -1, True):
        with pytest.raises(ValueError):
            time_call(lambda: 1, repeat=bad_repeat)


def test_py_per_002_batched_insert() -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE users (id TEXT, name TEXT)")
    insert_users_batched(conn, [("1", "a"), ("2", "b")])
    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()
    assert count is not None and count[0] == 2
    insert_users_one_by_one_unsafe(conn, [("3", "c")])
    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()
    assert count is not None and count[0] == 3


def test_py_nam_002_boolean_naming() -> None:
    assert can_checkout(is_active=True, item_count=1)
    assert not can_checkout(is_active=False, item_count=1)
    assert checkout_flag_unsafe(not_disabled=True, items=1)


def test_py_mod_003_shared_helper() -> None:
    assert shared_status_label("open") == "待处理"
    assert shared_status_label("other") == "other"
    # Same semantics, only the import placement differs.
    assert status_label_local_import_unsafe("open") == shared_status_label("open")
    assert status_label_local_import_unsafe("other") == shared_status_label("other")


def test_py_obj_003_eq_hash_consistency() -> None:
    assert hash(MoneyKey("CNY", 100)) == hash(MoneyKey("CNY", 100))
    assert len({MoneyKey("CNY", 100), MoneyKey("CNY", 100)}) == 1
    key = MoneyKeyUnsafe("CNY", 100)
    bag = {key}
    key.cents = 200
    assert key not in bag  # hash moved with the mutable field


def test_py_itr_002_generator_closing() -> None:
    closed: list[bool] = []

    def inner() -> object:
        try:
            yield " a "
            yield "b"
        finally:
            closed.append(True)

    gen = iter_lines_closing(inner())  # type: ignore[arg-type]
    assert next(gen) == "a"
    gen.close()
    assert closed == [True]
    closed.clear()
    # Keep our own reference to the inner generator: the unsafe wrapper
    # never closes it explicitly, so while a reference remains it stays
    # open. (Without this reference CPython refcounting would finalize
    # it as a side effect, which is exactly the unreliable cleanup the
    # rule warns against relying on.)
    inner_gen = inner()
    unsafe = iter_lines_unclosed_unsafe(inner_gen)  # type: ignore[arg-type]
    assert next(iter(unsafe)) == "a"
    unsafe.close()
    assert closed == []  # inner generator left dangling
    inner_gen.close()  # type: ignore[attr-defined]
    assert closed == [True]


def test_py_fun_003_pure_logic() -> None:
    assert discount_cents(1000, vip=True) == 900
    assert discount_cents(1000, vip=False) == 1000
    assert discount_with_clock_unsafe(1000) in (900, 1000)  # depends on wall clock


def test_py_cls_003_protocol_composition() -> None:
    class Flat:
        def price_cents(self, sku: str) -> int:
            return 50

    assert total_with_pricer(Flat(), ["a", "b"]) == 100
    # Composition: wrap an injected pricer instead of subclassing.
    assert total_with_pricer(DiscountedPricer(Flat(), percent_off=10), ["a", "b"]) == 90
    # Counterexample: the deep chain forces unrelated stubs on a pricer.
    vip = DeepPricerHierarchyUnsafe.VipPricer()
    assert vip.price_cents("ab") == 180
    with pytest.raises(NotImplementedError):
        vip.export_pdf()
    with pytest.raises(NotImplementedError):
        vip.audit_log()


def test_py_typ_003_literal_status() -> None:
    assert status_label("paid") == "已支付"
    assert status_label_unsafe("paied") == "未知"


def test_py_val_002_aggregate_errors() -> None:
    rows: list[dict[str, object]] = [{"sku": 1, "qty": 0}, {"qty": -1}]
    errors = validate_rows(rows)
    assert len(errors) == 4
    assert len(validate_rows_unsafe(rows)) == 1
    assert validate_rows([{"sku": "a", "qty": True}]) != []
    assert validate_rows([{"sku": "", "qty": 1}]) != []
    assert validate_rows([{"sku": "   ", "qty": 1}]) != []  # blank is not a sku
    many: list[dict[str, object]] = [{"sku": 1, "qty": 0}] * 100
    truncated = validate_rows(many, max_errors=5)
    assert len(truncated) == 6
    assert truncated[-1] == "stopped: showing 5 of 200 errors"
    # Exactly at the cap is not truncation; no errors is not truncation.
    exact = validate_rows([{"sku": 1, "qty": 0}], max_errors=2)
    assert len(exact) == 2 and not exact[-1].startswith("stopped")
    assert validate_rows([{"sku": "a", "qty": 1}], max_errors=1) == []
    for bad_cap in (0, -1, True):
        with pytest.raises(ValueError):
            validate_rows([], max_errors=bad_cap)


def test_py_exc_003_exception_hierarchy() -> None:
    assert issubclass(TransientError, DomainError)
    assert TransientError.retryable is True
    assert DomainError.retryable is False
    assert TransientError.code == "transient_error"
    with pytest.raises(RuntimeError):
        raise_bare_unsafe()


def test_py_fio_002_atomic_write(tmp_path: Path) -> None:
    target = tmp_path / "state.txt"
    target.write_text("old", encoding="utf-8")
    target.chmod(0o640)
    write_text_atomic(target, "new\r\nline\r")
    assert target.read_bytes() == b"new\nline\n"  # LF only, like PY-FIO-001
    if os.name == "posix":
        # Permission bits are a POSIX concept; Windows chmod only
        # toggles the read-only flag, so there is nothing to carry over.
        assert target.stat().st_mode & 0o777 == 0o640  # not mkstemp 0600
    assert list(tmp_path.iterdir()) == [target]
    direct = tmp_path / "direct.txt"
    write_text_direct_unsafe(direct, "x")
    assert direct.read_text(encoding="utf-8") == "x"


def test_py_tim_002_zoneinfo_boundary() -> None:
    moment = datetime(2026, 12, 27, 17, 0, tzinfo=UTC)
    assert to_shanghai_date(moment) == "2026-12-28"
    with pytest.raises(ValueError):
        to_shanghai_date(datetime(2026, 12, 27, 17, 0))
    # Fixed -5 is EST; in July New York is EDT (-4), a day off near midnight.
    summer = datetime(2026, 7, 1, 4, 30, tzinfo=UTC)
    assert summer.astimezone(ZoneInfo("America/New_York")).date().isoformat() == (
        "2026-07-01"
    )
    assert to_new_york_date_fixed_offset_unsafe(summer) == "2026-06-30"

    class NoOffset(tzinfo):
        def utcoffset(self, dt: datetime | None) -> timedelta | None:
            return None

        def dst(self, dt: datetime | None) -> timedelta | None:
            return None

        def tzname(self, dt: datetime | None) -> str | None:
            return None

    with pytest.raises(ValueError):
        to_shanghai_date(datetime(2026, 12, 27, 17, 0, tzinfo=NoOffset()))


def test_py_con_002_bounded_queue() -> None:
    q = make_bounded_queue(2)
    q.put(1)
    q.put(2)
    assert q.full()
    assert make_unbounded_queue_unsafe().maxsize == 0
    with pytest.raises(ValueError):
        make_bounded_queue(0)


def test_py_asy_003_timeout_distinguished() -> None:
    async def slow() -> int:
        await asyncio.sleep(10)
        return 1

    async def quick() -> int:
        return 7

    async def inner_timeout() -> int:
        raise TimeoutError("downstream read timed out")

    async def run() -> None:
        # Normal completion passes through.
        assert await fetch_with_deadline(quick(), 1.0) == 7
        # Our deadline firing is its own exception type.
        with pytest.raises(DeadlineExceededError):
            await fetch_with_deadline(slow(), 0.01)
        # An inner TimeoutError is not relabeled as our deadline.
        with pytest.raises(TimeoutError) as caught:
            await fetch_with_deadline(inner_timeout(), 60.0)
        assert not isinstance(caught.value, DeadlineExceededError)
        # External cancellation stays CancelledError.
        task = asyncio.create_task(fetch_with_deadline(slow(), 60.0))
        await asyncio.sleep(0.01)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(run())
    assert asyncio.run(fetch_no_deadline_unsafe(quick())) == 7


def test_py_net_002_pool_limits() -> None:
    assert ClientPoolConfig().max_connections == 50
    assert pool_config_unbounded_unsafe()["max_connections"] is None
    with pytest.raises(ValueError):
        ClientPoolConfig(max_connections=0)
    with pytest.raises(ValueError):
        ClientPoolConfig(max_connections=True)


def test_py_pkg_002_optional_dependency_hint() -> None:
    assert "install" in optional_feature_hint("pandas")
    assert optional_feature_hint_unsafe("pandas") == "error"


def test_py_llm_002_prompt_versioning() -> None:
    cfg = PromptVersion("summarize", 3, "summarize this", "model-x", 0.2)
    assert cfg.version == 3
    assert cfg.prompt == "summarize this"
    assert prompt_config_unsafe()["model"] == "latest"


def test_py_agt_002_diff_scope() -> None:
    assert diff_scope_ok(["src/a.py"], ("src/",))
    assert diff_scope_ok(["./src//a.py"], ("src",))
    assert not diff_scope_ok(["src/a.py", "docs/b.md"], ("src/",))
    assert not diff_scope_ok(["src_evil/x.py"], ("src",))
    assert not diff_scope_ok(["src/../secret.py"], ("src/",))
    assert not diff_scope_ok(["src/sub/../../secret.py"], ("src/",))
    assert not diff_scope_ok(["/etc/passwd"], ("src/",))
    assert not diff_scope_ok(["src/a.py"], ("../src/",))
    assert diff_scope_ok_unsafe(["anything.py"])


# --- Second-round coverage assertions for the added patterns. ---


def test_py_sec_002_identifier_whitelist_and_dynamic_condition() -> None:
    from examples.patterns.extended_rules import search_users, sorted_users
    from fixtures.counterexamples.extended_rules import sorted_users_unsafe

    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE users (id TEXT, name TEXT)")
    conn.executemany("INSERT INTO users VALUES (?, ?)", [("2", "bob"), ("1", "alice")])
    assert sorted_users(conn, "name") == ["alice", "bob"]
    assert sorted_users(conn, "id") == ["alice", "bob"]
    with pytest.raises(ValueError):
        sorted_users(conn, "name; DROP TABLE users")
    assert search_users(conn, "alice") == ["alice"]
    assert search_users(conn, None) == ["alice", "bob"]
    assert search_users(conn, "alice' OR '1'='1") == []
    # Unsafe: the sort key is spliced in, an expression changes the order.
    assert sorted_users_unsafe(conn, "id DESC") == ["bob", "alice"]


def test_py_sec_003_allowlist_separator_timeout_and_env() -> None:
    from examples.patterns.extended_rules import argv_for_tool, run_echo_safely
    from fixtures.counterexamples.extended_rules import (
        argv_for_tool_unsafe,
        argv_with_secret_unsafe,
    )

    assert argv_for_tool("echo-tool", "--force") == ["echo-tool", "--", "--force"]
    with pytest.raises(ValueError):
        argv_for_tool("/tmp/evil", "x")
    assert argv_for_tool_unsafe("/tmp/evil", "--force")[1] == "--force"
    assert "s3cret" in argv_with_secret_unsafe("s3cret")
    assert run_echo_safely("hi; rm -rf /") == "hi; rm -rf /"
    with pytest.raises(ValueError):
        run_echo_safely("x", timeout=0)


def test_py_sec_004_field_validation_after_parse() -> None:
    from examples.patterns.extended_rules import validate_settings_fields
    from fixtures.counterexamples.extended_rules import (
        settings_fields_unchecked_unsafe,
    )

    assert validate_settings_fields({"port": 8080}) == {"port": 8080, "debug": False}
    bad_cases: list[dict[str, object]] = [
        {"port": True},
        {"port": 0},
        {"port": 70000},
        {"port": "80"},
    ]
    for bad in bad_cases:
        with pytest.raises(ValueError):
            validate_settings_fields(bad)
    assert settings_fields_unchecked_unsafe({"port": "80"}) == {"port": "80"}


def test_py_log_001_correlation_id_and_template(
    caplog: pytest.LogCaptureFixture,
) -> None:
    from examples.patterns.extended_rules import bind_request_id, log_order_template
    from fixtures.counterexamples.extended_rules import log_prefixed_unsafe

    logger = logging.getLogger("py_log_001b")
    adapter = bind_request_id(logger, "req-9")
    with caplog.at_level(logging.INFO, logger="py_log_001b"):
        adapter.info("started")
        log_order_template(logger, "A-2")
        log_prefixed_unsafe(logger, "req-9", "A-2")
    assert caplog.records[0].request_id == "req-9"  # type: ignore[attr-defined]
    assert caplog.records[1].getMessage() == "order A-2 completed"
    assert caplog.records[1].args == ("A-2",)  # template kept separate
    assert caplog.records[2].args in ((), None)  # pre-built string


def test_py_log_002_exception_stack_and_masking(
    caplog: pytest.LogCaptureFixture,
) -> None:
    from examples.patterns.extended_rules import log_failure_once
    from fixtures.counterexamples.extended_rules import log_failure_unsafe

    logger = logging.getLogger("py_log_002b")
    try:
        raise RuntimeError("boom at 10.0.0.9")
    except RuntimeError as exc:
        with caplog.at_level(logging.ERROR, logger="py_log_002b"):
            log_failure_once(logger, exc, "sk-live-1234567890")
            log_failure_unsafe(logger, exc, "sk-live-1234567890")
    good, bad = caplog.records
    assert good.exc_info is not None and good.exc_info[0] is RuntimeError
    assert "sk-live" not in good.getMessage()
    assert bad.exc_info is None  # stack lost
    assert "sk-live-1234567890" in bad.getMessage()


def test_py_log_003_info_and_debug_gate() -> None:
    from examples.patterns.extended_rules import diagnostic_level

    assert level_for_outcome(recovered=False, needs_human=False) == logging.INFO
    assert diagnostic_level(debug_enabled=False) == logging.INFO
    assert diagnostic_level(debug_enabled=True) == logging.DEBUG


def test_py_tst_002_env_isolation(monkeypatch: pytest.MonkeyPatch) -> None:
    import os

    from examples.patterns.extended_rules import isolated_env
    from fixtures.counterexamples.extended_rules import set_env_unsafe

    monkeypatch.delenv("EXT_RULE_FLAG", raising=False)
    with isolated_env("EXT_RULE_FLAG", "1"):
        assert os.environ["EXT_RULE_FLAG"] == "1"
    assert "EXT_RULE_FLAG" not in os.environ
    set_env_unsafe("EXT_RULE_FLAG", "leaked")
    try:
        assert os.environ["EXT_RULE_FLAG"] == "leaked"  # still set afterwards
    finally:
        monkeypatch.delenv("EXT_RULE_FLAG", raising=False)


def test_py_web_003_status_mapping_fields_and_unknown() -> None:
    from examples.patterns.extended_rules import (
        http_error,
        unknown_error_response,
        validation_error_response,
    )
    from fixtures.counterexamples.extended_rules import http_error_unsafe

    status, body = http_error("not_found", "req-1")
    assert status == 404 and body["code"] == "NOT_FOUND"
    assert http_error("conflict", "req-1")[0] == 409
    with pytest.raises(ValueError):
        http_error("teapot-ish", "req-1")
    status, vbody = validation_error_response({"qty": "must be positive"}, "req-2")
    assert status == 422
    assert vbody["fields"] == {"qty": "must be positive"}
    status, ubody = unknown_error_response("req-3")
    assert status == 500 and "Traceback" not in str(ubody)
    bad_status, bad_body = http_error_unsafe("db", RuntimeError("10.0.0.9 down"))
    assert bad_status == 599 and "10.0.0.9" in bad_body["error"]


def test_py_web_004_whitelist_binding_and_unknown_fields() -> None:
    from examples.patterns.extended_rules import bind_user_update, read_user_response
    from fixtures.counterexamples.extended_rules import bind_user_update_unsafe

    payload = {"name": "alice", "is_admin": True, "future_field": 1}
    assert bind_user_update(payload) == {"name": "alice"}
    assert bind_user_update_unsafe(payload)["is_admin"] is True
    assert read_user_response({"id": "u1", "name": "alice", "new": 1}) == (
        "u1",
        "alice",
    )


def test_py_dbt_003_needed_columns_stable_order_bound() -> None:
    from examples.patterns.extended_rules import recent_users
    from fixtures.counterexamples.extended_rules import recent_users_unsafe

    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE users (id TEXT, name TEXT, created_at TEXT, bio TEXT)")
    conn.executemany(
        "INSERT INTO users VALUES (?, ?, ?, ?)",
        [("2", "bob", "2026-01-01", "x"), ("1", "alice", "2026-01-01", "y")],
    )
    assert recent_users(conn, 1) == [("1", "alice")]  # id breaks the tie
    with pytest.raises(ValueError):
        recent_users(conn, 0)
    assert len(recent_users_unsafe(conn)[0]) == 4  # bio dragged along


def test_py_dbt_004_idempotent_migration_steps() -> None:
    from examples.patterns.extended_rules import apply_migration_steps
    from fixtures.counterexamples.extended_rules import rerun_migration_unsafe

    applied: set[str] = set()
    ran: list[str] = []
    steps = ["add-column", "backfill", "switch-reads"]
    assert apply_migration_steps(steps, applied, ran.append) == steps
    assert apply_migration_steps(steps, applied, ran.append) == []
    assert ran == steps
    rerun_migration_unsafe(steps, ran.append)
    assert ran == steps + steps  # unsafe redoes finished work


def test_py_dbt_005_bounded_negative_cache_and_singleflight() -> None:
    from examples.patterns.extended_rules import BoundedTtlCache
    from fixtures.counterexamples.extended_rules import UnboundedCacheUnsafe

    now = [0.0]
    cache = BoundedTtlCache(
        maxsize=2, ttl=100.0, negative_ttl=5.0, clock=lambda: now[0]
    )
    loads: list[str] = []

    def load_missing() -> None:
        loads.append("missing")
        return None

    assert cache.get_or_load("absent", load_missing) is None
    assert cache.get_or_load("absent", load_missing) is None
    assert loads == ["missing"]  # negative entry absorbs the repeat
    now[0] = 6.0  # negative TTL over, positive would still be fresh
    assert cache.get_or_load("absent", load_missing) is None
    assert loads == ["missing", "missing"]
    assert cache.get_or_load("a", lambda: 1) == 1
    assert cache.get_or_load("b", lambda: 2) == 2
    assert len(cache) == 2  # capacity bound evicted the oldest
    with pytest.raises(ValueError):
        BoundedTtlCache(maxsize=0, ttl=1.0, negative_ttl=1.0, clock=lambda: 0.0)
    unsafe = UnboundedCacheUnsafe()
    for i in range(5):
        unsafe.get_or_load(str(i), lambda: None)
    assert len(unsafe) == 5


def test_py_cli_001_streams_and_partial_exit_code() -> None:
    from examples.patterns.extended_rules import emit_batch_results
    from fixtures.counterexamples.extended_rules import emit_batch_results_unsafe

    out: list[str] = []
    err: list[str] = []
    code = emit_batch_results([("a", True), ("b", False)], out.append, err.append)
    assert code == 3
    assert out == ["ok a"] and err == ["failed b"]
    assert emit_batch_results([("a", True)], out.append, err.append) == 0
    mixed: list[str] = []
    assert emit_batch_results_unsafe([("b", False)], mixed.append) == 0
    assert mixed == ["failed b"]  # failure pollutes the result stream


def test_py_cli_002_choices_mutex_and_dangerous_gate() -> None:
    from examples.patterns.extended_rules import build_cli_parser, plan_dangerous_action
    from fixtures.counterexamples.extended_rules import plan_dangerous_action_unsafe

    parser = build_cli_parser()
    assert parser.parse_args(["--format", "csv"]).format == "csv"
    with pytest.raises(SystemExit) as bad_choice:
        parser.parse_args(["--format", "xml"])
    assert bad_choice.value.code == 2
    with pytest.raises(SystemExit):
        parser.parse_args(["--json", "--text"])
    assert plan_dangerous_action(dry_run=True, confirmed=False) == "preview"
    assert plan_dangerous_action(dry_run=False, confirmed=True) == "execute"
    with pytest.raises(ValueError):
        plan_dangerous_action(dry_run=False, confirmed=False)
    assert plan_dangerous_action_unsafe(dry_run=True, confirmed=False) == "execute"


def test_py_per_001_before_after_same_result() -> None:
    from examples.patterns.extended_rules import compare_before_after
    from fixtures.counterexamples.extended_rules import claim_speedup_unsafe

    numbers = compare_before_after(
        lambda: sum_squares_slow_unsafe(50),
        lambda: sum(i * i for i in range(50)),
    )
    assert numbers["before_seconds"] >= 0 and numbers["after_seconds"] >= 0
    with pytest.raises(ValueError):
        compare_before_after(lambda: 1, lambda: 2)
    assert "10x" in claim_speedup_unsafe()


def test_py_per_002_chunked_insert_cap() -> None:
    from examples.patterns.extended_rules import insert_users_chunked
    from fixtures.counterexamples.extended_rules import (
        insert_users_unbounded_batch_unsafe,
    )

    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE users (id TEXT, name TEXT)")
    rows = [(str(i), f"u{i}") for i in range(5)]
    assert insert_users_chunked(conn, rows, chunk_size=2) == 3
    with pytest.raises(ValueError):
        insert_users_chunked(conn, rows, chunk_size=0)
    assert insert_users_unbounded_batch_unsafe(conn, [("9", "z")]) == 1


def test_py_nam_002_plural_and_query_without_side_effect() -> None:
    from examples.patterns.extended_rules import index_users_by_id
    from fixtures.counterexamples.extended_rules import get_user_unsafe

    assert index_users_by_id([("1", "alice")]) == {"1": "alice"}
    users = {"1": "alice"}
    assert get_user_unsafe(users, "2") == "unknown"
    assert "2" in users  # the 'get' quietly wrote


def test_py_mod_003_dependency_inversion() -> None:
    from examples.patterns.extended_rules import OrderService
    from fixtures.counterexamples.extended_rules import OrderServiceHardwiredUnsafe

    sent: list[str] = []

    class FakeNotifier:
        def notify(self, message: str) -> None:
            sent.append(message)

    assert OrderService(FakeNotifier()).place_order("A-1") == "A-1"
    assert sent == ["order A-1 placed"]
    assert OrderServiceHardwiredUnsafe().place_order("A-1") == "A-1"


def test_py_fun_003_thin_edge_adapter() -> None:
    from examples.patterns.extended_rules import price_order_edge
    from fixtures.counterexamples.extended_rules import price_order_mixed_unsafe

    written: list[int] = []
    assert price_order_edge(lambda: 1000, written.append, vip=True) == 900
    assert written == [900]
    totals = [1000]
    price_order_mixed_unsafe(totals)
    assert totals[0] in (900, 1000)  # input mutated, clock decides


def test_py_typ_003_final_and_newtype() -> None:
    from examples.patterns.extended_rules import (
        MAX_PAGE_SIZE,
        UserId,
        greeting_for_user,
    )
    from fixtures.counterexamples.extended_rules import greeting_for_id_unsafe

    assert MAX_PAGE_SIZE == 100
    assert greeting_for_user(UserId("u1"), {UserId("u1"): "alice"}) == "hello alice"
    # Runtime cannot tell the ids apart; that is what the static type is for.
    assert greeting_for_id_unsafe("u1", {"u1": "alice"}) == "hello alice"
    assert status_label("shipped") == "已发货"
    with pytest.raises(KeyError):
        status_label("paied")  # type: ignore[arg-type]


def test_py_val_002_single_command_fail_fast() -> None:
    from examples.patterns.extended_rules import apply_single_command
    from fixtures.counterexamples.extended_rules import apply_single_command_unsafe

    state: dict[str, int] = {}
    apply_single_command(state, "sku-1", 3)
    assert state == {"sku-1": 3}
    with pytest.raises(ValueError):
        apply_single_command(state, "sku-1", 0)
    assert state == {"sku-1": 3}  # untouched on failure
    with pytest.raises(ValueError):
        apply_single_command_unsafe(state, "sku-1", -1)
    assert state == {"sku-1": 2}  # unsafe already subtracted


def test_py_exc_003_permanent_retry_and_boundary_fields() -> None:
    from examples.patterns.extended_rules import (
        PermanentError,
        domain_error_fields,
        should_retry,
    )
    from fixtures.counterexamples.extended_rules import should_retry_unsafe

    transient = TransientError("downstream timeout", entity_id="order-1")
    permanent = PermanentError("bad sku", entity_id="order-2")
    assert should_retry(transient) is True
    assert should_retry(permanent) is False
    assert should_retry(RuntimeError("timeout")) is False
    assert domain_error_fields(transient) == {
        "code": "transient_error",
        "retryable": True,
        "entity_id": "order-1",
    }
    # Prose matching retries a permanent error that mentions timeouts.
    assert should_retry_unsafe(PermanentError("timeout value out of range")) is True


def test_py_fio_002_durable_write_and_failure_cleanup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import os

    target = tmp_path / "state.txt"
    write_text_atomic(target, "durable", durable=True)
    assert target.read_text(encoding="utf-8") == "durable"

    def fail_replace(src: object, dst: object) -> None:
        raise OSError("simulated replace failure")

    monkeypatch.setattr(os, "replace", fail_replace)
    with pytest.raises(OSError):
        write_text_atomic(target, "never lands")
    monkeypatch.undo()
    assert target.read_text(encoding="utf-8") == "durable"  # old file intact
    assert list(tmp_path.iterdir()) == [target]  # temp cleaned up


def test_py_con_002_full_policy_depth_and_drain() -> None:
    import queue as queue_module

    from examples.patterns.extended_rules import BoundedWorkQueue
    from fixtures.counterexamples.extended_rules import DroppingQueueUnsafe

    work = BoundedWorkQueue(maxsize=2)
    work.put(1)
    work.put(2)
    assert work.depth() == 2
    with pytest.raises(queue_module.Full):
        work.put(3)
    assert work.close_and_drain() == [1, 2]
    with pytest.raises(ValueError):
        work.put(4)
    dropping = DroppingQueueUnsafe()
    dropping.put(1)
    assert dropping.close_and_drain() == []


def test_py_asy_003_nested_budget_headroom() -> None:
    from examples.patterns.extended_rules import nested_deadline_budget
    from fixtures.counterexamples.extended_rules import inner_budget_unsafe

    assert nested_deadline_budget(10.0, [3.0, 4.0], parallel=False) == 3.0
    assert nested_deadline_budget(10.0, [3.0, 4.0], parallel=True) == 6.0
    with pytest.raises(ValueError):
        nested_deadline_budget(10.0, [6.0, 6.0], parallel=False)
    assert inner_budget_unsafe(10.0, 2) == [10.0, 10.0]


def test_py_net_002_reuse_pool_full_and_close() -> None:
    from examples.patterns.extended_rules import (
        ClientPoolConfig,
        PoolExhaustedError,
        SharedHttpClient,
    )
    from fixtures.counterexamples.extended_rules import new_client_per_request_unsafe

    config = ClientPoolConfig(
        max_connections=1, connect_timeout=2.0, read_timeout=9.0, pool_full="error"
    )
    assert (config.connect_timeout, config.read_timeout) == (2.0, 9.0)
    for kwargs in (
        {"connect_timeout": 0},
        {"read_timeout": float("inf")},
        {"pool_full": "queue-forever"},
    ):
        with pytest.raises(ValueError):
            ClientPoolConfig(**kwargs)
    with SharedHttpClient(config) as client:
        client.acquire()
        with pytest.raises(PoolExhaustedError):
            client.acquire()
        client.release()
        client.acquire()  # same client reused, no new handshake
        client.release()
        assert client.requests_served == 2
    assert client.closed
    with pytest.raises(ValueError):
        client.acquire()
    assert new_client_per_request_unsafe() is not new_client_per_request_unsafe()


def test_py_pkg_002_optional_import_and_stdlib_first() -> None:
    from examples.patterns.extended_rules import (
        load_optional_feature,
        parse_config_with_stdlib,
    )
    from fixtures.counterexamples.extended_rules import import_optional_unsafe

    assert load_optional_feature("json", "reports").__name__ == "json"
    with pytest.raises(RuntimeError, match=r"app\[reports\]"):
        load_optional_feature("no_such_optional_module_xyz", "reports")
    with pytest.raises(ModuleNotFoundError):
        import_optional_unsafe("no_such_optional_module_xyz")
    assert parse_config_with_stdlib('{"a": 1}') == {"a": 1}
    assert "pandas" in optional_feature_hint("pandas")


def test_py_llm_002_eval_gate_log_fields_and_pinned_model() -> None:
    from examples.patterns.extended_rules import (
        prompt_eval_gate,
        prompt_request_log_fields,
    )
    from fixtures.counterexamples.extended_rules import promote_prompt_unsafe

    cfg = PromptVersion("summarize", 3, "summarize this", "model-x", 0.2)
    assert prompt_request_log_fields(cfg) == {
        "prompt_name": "summarize",
        "prompt_version": 3,
        "model": "model-x",
    }
    assert prompt_eval_gate(candidate_passed=95, total=100, baseline_rate=0.9)
    assert not prompt_eval_gate(candidate_passed=80, total=100, baseline_rate=0.9)
    assert promote_prompt_unsafe(0, 100) is True
    with pytest.raises(ValueError):
        PromptVersion("summarize", 4, "summarize this", "latest", 0.2)
    with pytest.raises(ValueError):
        PromptVersion("summarize", 0, "summarize this", "model-x", 0.2)


def test_py_obj_003_eq_returns_not_implemented() -> None:
    assert MoneyKey("CNY", 100).__eq__("CNY-100") is NotImplemented
    assert MoneyKeyUnsafe("CNY", 100).__eq__("CNY-100") is False
    assert MoneyKey("CNY", 100) != MoneyKey("CNY", 200)


def test_py_sec_005_absolute_and_symlink_escape(tmp_path: Path) -> None:
    root = tmp_path / "data"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("s", encoding="utf-8")
    with pytest.raises(ValueError):
        resolve_under_root(root, str(outside / "secret.txt"))
    link = root / "link"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except OSError:
        if os.name != "nt":
            raise
        result = subprocess.run(
            ["cmd.exe", "/c", "mklink", "/J", str(link), str(outside)],
            capture_output=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr or result.stdout
    with pytest.raises(ValueError):
        resolve_under_root(root, "link/secret.txt")


def test_py_itr_002_managed_lines_break_closes() -> None:
    from examples.patterns.extended_rules import managed_lines

    closed: list[bool] = []

    def inner() -> object:
        try:
            yield " a "
            yield "b"
        finally:
            closed.append(True)

    with managed_lines(inner()) as lines:  # type: ignore[arg-type]
        assert next(lines) == "a"
    assert closed == [True]
