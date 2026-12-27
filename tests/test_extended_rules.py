"""Behavior tests for extended handbook rules."""

from __future__ import annotations

import argparse
import asyncio
import logging
import pickle
import random
import sqlite3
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
    write_text_atomic,
)
from fixtures.counterexamples.extended_rules import (
    build_echo_command_unsafe,
    clamp_page_size_unsafe,
    cli_exit_code_unsafe,
    describe_secret_unsafe,
    error_envelope_unsafe,
    find_user_name_unsafe,
    hash_password_fast_unsafe,
    join_under_root_unsafe,
    level_for_outcome_unsafe,
    make_unbounded_queue_unsafe,
    migration_plan_unsafe,
    paginate_unsafe,
    parse_positive_int_unsafe,
    parse_settings_pickle_unsafe,
    pool_config_unbounded_unsafe,
    prompt_config_unsafe,
    serialize_user_unsafe,
    shared_cart_unsafe,
    status_label_unsafe,
    sum_squares_slow_unsafe,
    ttl_fixed_unsafe,
    validate_rows_unsafe,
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
    assert hash_password_fast_unsafe("x") == hash_password_fast_unsafe("x")


def test_py_log_001_template_keeps_fields(caplog: pytest.LogCaptureFixture) -> None:
    logger = logging.getLogger("py_log_001")
    with caplog.at_level(logging.INFO, logger="py_log_001"):
        log_order_done(logger, "A-1", 42)
    assert "order_id=A-1" in caplog.text
    assert "duration_ms=42" in caplog.text


def test_py_log_002_masking_hides_secret() -> None:
    masked = mask_secret("sk-live-1234567890")
    assert "1234567890" not in masked
    assert masked.startswith("sk-l")
    assert "sk-live" in describe_secret_unsafe("sk-live-1234567890")


def test_py_log_003_levels_by_actionability() -> None:
    assert level_for_outcome(recovered=True, needs_human=False) == logging.WARNING
    assert level_for_outcome(recovered=False, needs_human=True) == logging.ERROR
    assert level_for_outcome_unsafe(recovered=True, needs_human=False) == logging.ERROR


def test_py_tst_002_independent_state() -> None:
    first = fresh_cart()
    first.append("a")
    assert fresh_cart() == []
    shared_cart_unsafe().append("x")
    assert shared_cart_unsafe() == ["x"]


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


def test_py_web_002_pagination_cap_and_cursor() -> None:
    data = list(range(250))
    page, nxt = paginate(data, cursor=0, limit=10_000)
    assert len(page) == 100
    assert nxt == 100
    assert len(paginate_unsafe(data, limit=10_000)) == 250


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


def test_py_dbt_004_expand_contract_order() -> None:
    plan = migration_plan()
    assert plan[0].startswith("add")
    assert plan[-1].startswith("drop")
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


def test_py_nam_002_boolean_naming() -> None:
    assert can_checkout(is_active=True, item_count=1)
    assert not can_checkout(is_active=False, item_count=1)


def test_py_mod_003_shared_helper() -> None:
    assert shared_status_label("open") == "待处理"
    assert shared_status_label("other") == "other"


def test_py_obj_003_eq_hash_consistency() -> None:
    assert hash(MoneyKey("CNY", 100)) == hash(MoneyKey("CNY", 100))
    assert len({MoneyKey("CNY", 100), MoneyKey("CNY", 100)}) == 1


def test_py_itr_002_generator_closing() -> None:
    gen = iter_lines_closing([" a ", "", "b"])
    assert next(gen) == "a"
    gen.close()
    assert list(iter_lines_closing([" x "])) == ["x"]


def test_py_fun_003_pure_logic() -> None:
    assert discount_cents(1000, vip=True) == 900
    assert discount_cents(1000, vip=False) == 1000


def test_py_cls_003_protocol_composition() -> None:
    class Flat:
        def price_cents(self, sku: str) -> int:
            return 50

    assert total_with_pricer(Flat(), ["a", "b"]) == 100


def test_py_typ_003_literal_status() -> None:
    assert status_label("paid") == "已支付"
    assert status_label_unsafe("paied") == "未知"


def test_py_val_002_aggregate_errors() -> None:
    rows: list[dict[str, object]] = [{"sku": 1, "qty": 0}, {"qty": -1}]
    errors = validate_rows(rows)
    assert len(errors) == 4
    assert len(validate_rows_unsafe(rows)) == 1


def test_py_exc_003_exception_hierarchy() -> None:
    assert issubclass(TransientError, DomainError)
    assert TransientError.retryable is True
    assert DomainError.retryable is False


def test_py_fio_002_atomic_write(tmp_path: Path) -> None:
    target = tmp_path / "state.txt"
    target.write_text("old", encoding="utf-8")
    write_text_atomic(target, "new")
    assert target.read_text(encoding="utf-8") == "new"
    assert list(tmp_path.iterdir()) == [target]


def test_py_tim_002_zoneinfo_boundary() -> None:
    moment = datetime(2026, 12, 27, 17, 0, tzinfo=UTC)
    assert to_shanghai_date(moment) == "2026-12-28"


def test_py_con_002_bounded_queue() -> None:
    q = make_bounded_queue(2)
    q.put(1)
    q.put(2)
    assert q.full()
    assert make_unbounded_queue_unsafe().maxsize == 0


def test_py_asy_003_timeout_distinguished() -> None:
    async def slow() -> int:
        await asyncio.sleep(10)
        return 1

    async def run() -> None:
        with pytest.raises(TimeoutError):
            await fetch_with_deadline(slow(), 0.01)

    asyncio.run(run())


def test_py_net_002_pool_limits() -> None:
    assert ClientPoolConfig().max_connections == 50
    assert pool_config_unbounded_unsafe()["max_connections"] == 0


def test_py_pkg_002_optional_dependency_hint() -> None:
    assert "install" in optional_feature_hint("pandas")


def test_py_llm_002_prompt_versioning() -> None:
    cfg = PromptVersion("summarize", 3, "model-x", 0.2)
    assert cfg.version == 3
    assert prompt_config_unsafe()["model"] == "latest"


def test_py_agt_002_diff_scope() -> None:
    assert diff_scope_ok(["src/a.py"], ("src/",))
    assert not diff_scope_ok(["src/a.py", "docs/b.md"], ("src/",))
