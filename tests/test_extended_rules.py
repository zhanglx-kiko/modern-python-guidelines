"""Behavior tests for extended handbook rules."""

from __future__ import annotations

import argparse
import asyncio
import logging
import pickle
import random
import sqlite3
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from examples.patterns.extended_rules import (
    ClientPoolConfig,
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
    BasePricerUnsafe,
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
    is_expired_unsafe,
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
    status_label_unsafe,
    status_label_with_local_import_unsafe,
    sum_squares_slow_unsafe,
    to_local_date_unsafe,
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
    _PWNED.clear()

    class Exploit:
        def __reduce__(self) -> tuple[object, tuple[str]]:
            return (_mark_pwned, ("pwned",))

    parse_settings_pickle_unsafe(pickle.dumps(Exploit()))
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
    ("given", "expected"), [(0, 1), (-5, 1), (1, 1), (50, 50), (100, 100), (101, 100)]
)
def test_py_tst_003_boundary_table(given: int, expected: int) -> None:
    assert clamp_page_size(given) == expected
    if given < 1:
        assert clamp_page_size_unsafe(given) != expected


def test_py_tst_004_fake_clock_boundary() -> None:
    clock = FakeClock(100.0)
    assert clock.now() == 100.0
    clock.advance(5.0)
    assert clock.now() == 105.0
    assert is_expired_unsafe(0.0) is True  # real clock: uncontrollable in tests


def test_py_web_002_pagination_cap_and_cursor() -> None:
    data = [(f"2026-01-01T00:{i // 60:02d}:{i % 60:02d}", i) for i in range(250)]
    page, nxt = paginate(data, cursor=None, limit=10_000)
    assert len(page) == 100
    assert nxt == page[-1]
    page2, _ = paginate(data, cursor=nxt, limit=10)
    assert page2[0][1] == 100
    assert len(paginate_unsafe([row[1] for row in data], limit=10_000)) == 250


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
    assert all(80.0 <= v <= 120.0 for v in values)
    assert ttl_fixed_unsafe(100) == 100.0


def test_py_cli_001_exit_code_classes() -> None:
    assert cli_exit_code(usage_error=False, failures=0) == 0
    assert cli_exit_code(usage_error=False, failures=3) == 1
    assert cli_exit_code(usage_error=True, failures=0) == 2
    assert cli_exit_code_unsafe(usage_error=True, failures=3) == 0


def test_py_cli_002_argument_validation() -> None:
    assert parse_positive_int("3") == 3
    with pytest.raises(argparse.ArgumentTypeError):
        parse_positive_int("0")
    assert parse_positive_int_unsafe("0") == 0


def test_py_per_001_measurement_harness() -> None:
    result, seconds = time_call(lambda: sum_squares_slow_unsafe(100))
    assert result == sum(i * i for i in range(100))
    assert seconds >= 0.0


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
    assert status_label_with_local_import_unsafe("open") == '{"status": "open"}'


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
    unsafe = iter_lines_unclosed_unsafe(inner())  # type: ignore[arg-type]
    assert next(iter(unsafe)) == "a"
    unsafe.close()
    assert closed == []  # inner generator left dangling


def test_py_fun_003_pure_logic() -> None:
    assert discount_cents(1000, vip=True) == 900
    assert discount_cents(1000, vip=False) == 1000
    assert discount_with_clock_unsafe(1000) in (900, 1000)  # depends on wall clock


def test_py_cls_003_protocol_composition() -> None:
    class Flat:
        def price_cents(self, sku: str) -> int:
            return 50

    assert total_with_pricer(Flat(), ["a", "b"]) == 100
    assert total_with_pricer(BasePricerUnsafe(), ["ab"]) == 200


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
    many: list[dict[str, object]] = [{"sku": 1, "qty": 0}] * 100
    assert validate_rows(many, max_errors=5)[-1].startswith("stopped")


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
    write_text_atomic(target, "new")
    assert target.read_text(encoding="utf-8") == "new"
    assert list(tmp_path.iterdir()) == [target]
    direct = tmp_path / "direct.txt"
    write_text_direct_unsafe(direct, "x")
    assert direct.read_text(encoding="utf-8") == "x"


def test_py_tim_002_zoneinfo_boundary() -> None:
    moment = datetime(2026, 12, 27, 17, 0, tzinfo=UTC)
    assert to_shanghai_date(moment) == "2026-12-28"
    with pytest.raises(ValueError):
        to_shanghai_date(datetime(2026, 12, 27, 17, 0))
    naive = datetime(2026, 12, 27, 17, 0)
    assert to_local_date_unsafe(naive) == "2026-12-28"  # fixed offset, no zone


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

    async def run() -> None:
        with pytest.raises(TimeoutError):
            await fetch_with_deadline(slow(), 0.01)

    asyncio.run(run())

    async def quick() -> int:
        return 7

    assert asyncio.run(fetch_no_deadline_unsafe(quick())) == 7


def test_py_net_002_pool_limits() -> None:
    assert ClientPoolConfig().max_connections == 50
    assert pool_config_unbounded_unsafe()["max_connections"] is None
    with pytest.raises(ValueError):
        ClientPoolConfig(max_connections=0)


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
    assert not diff_scope_ok(["src/a.py", "docs/b.md"], ("src/",))
    assert not diff_scope_ok(["src_evil/x.py"], ("src",))
    assert diff_scope_ok_unsafe(["anything.py"])
