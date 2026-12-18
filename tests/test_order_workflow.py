"""Follow the handbook examples across real SQLite transactions and offline boundaries."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from threading import Barrier

import pytest

from examples.patterns.concurrency_and_net import (
    GatewayReadTimeoutError,
    SubmitOrderRequest,
    SubmitStatus,
    submit_order_with_policy,
)
from examples.patterns.data_and_ai import (
    ReviewRequest,
    process_ai_extraction_candidates,
    stream_replenishment_bounded,
    submit_reviewed_extraction,
)
from examples.patterns.sqlite_transactions import (
    IdempotencyConflictError,
    InsufficientStockError,
    OrderLineInput,
    init_order_schema,
    read_persisted_order_detail,
    read_persisted_order_snapshot,
    reserve_inventory,
    save_replenishment_order_atomic,
    submit_order_idempotent_sqlite,
)
from examples.replenishment.importer import ImportErrorRecord, ReplenishmentRecord
from tools._common import REPO_ROOT


def test_import_restart_preserves_completed_lines_and_physical_numbers(
    tmp_path: Path,
) -> None:
    db = tmp_path / "import.db"
    init_order_schema(db)
    data = (
        (REPO_ROOT / "examples/data/mixed.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    )
    errors: list[ImportErrorRecord] = []
    created: list[bool] = []

    def persist(batch: tuple[ReplenishmentRecord, ...]) -> None:
        (row,) = batch
        result = submit_order_idempotent_sqlite(
            db,
            f"batch7/{row.line_number}",
            "planner",
            [OrderLineInput(row.sku, row.boxes)],
        )
        created.append(result.created)
        if len(created) == 1:
            raise InterruptedError("after commit, before checkpoint")

    def run() -> None:
        stream_replenishment_bounded(
            data, batch_size=1, on_batch=persist, on_error=errors.append
        )

    with pytest.raises(InterruptedError):
        run()
    assert read_persisted_order_detail(db, "batch7/1") == ("planner", [("A001", 3)])
    assert read_persisted_order_detail(db, "batch7/3") == (None, [])
    run()
    assert created == [True, False, True]
    assert [(e.line_number, e.code.value) for e in errors] == [
        (2, "invalid_boxes"),
        (4, "invalid_boxes"),
        (5, "invalid_boxes"),
    ]
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute(
            "SELECT order_no, sku, boxes FROM order_lines ORDER BY id"
        ).fetchall() == [("batch7/1", "A001", 3), ("batch7/3", "C003", 2)]
        assert conn.execute("SELECT count(*) FROM orders").fetchone() == (2,)


def test_receipt_loss_reconcile_and_safe_replay(tmp_path: Path) -> None:
    db = tmp_path / "gateway.db"
    init_order_schema(db)
    writes: list[bool] = []

    class Store:
        def submit(self, req: SubmitOrderRequest, *, timeout_seconds: float) -> str:
            assert 0 < timeout_seconds <= 1
            assert req.idempotency_key == req.order_no
            result = submit_order_idempotent_sqlite(
                db, req.order_no, "buyer", [OrderLineInput("A", req.boxes)]
            )
            writes.append(result.created)
            if result.created:
                raise GatewayReadTimeoutError
            return result.order_no

    for key, guaranteed in (("one", False), ("two", True)):
        outcome = submit_order_with_policy(
            Store(),
            SubmitOrderRequest(key, 4, key),
            per_call_timeout_seconds=1,
            total_budget_seconds=10,
            server_guarantees_replay=guaranteed,
            backoff_seconds=0,
        )
        if guaranteed:
            assert outcome.status is SubmitStatus.SUCCEEDED
            assert outcome.receipt_id == key and outcome.attempts == 2
        else:
            assert outcome.status is SubmitStatus.UNKNOWN_PENDING_RECONCILE
            assert outcome.receipt_id is None and outcome.attempts == 1
        assert read_persisted_order_detail(db, key) == ("buyer", [("A", 4)])
    assert writes == [True, True, False]


def test_empty_receipt_is_unresolved() -> None:
    class Silent:
        def submit(self, req: SubmitOrderRequest, *, timeout_seconds: float) -> str:
            return " "

    outcome = submit_order_with_policy(
        Silent(),
        SubmitOrderRequest("unknown", 2),
        per_call_timeout_seconds=1,
        total_budget_seconds=2,
    )
    assert outcome.status is SubmitStatus.UNKNOWN_PENDING_RECONCILE
    assert outcome.receipt_id is None and outcome.attempts == 1


def _assert_raw_text_rows(
    db: Path,
    headers: list[tuple[object, str, object, str]],
    lines: list[tuple[int, object, str, object, str, int, str]],
) -> None:
    """Compare every row and storage class without using the application readers."""
    with closing(sqlite3.connect(db)) as check:
        actual_headers = check.execute(
            "SELECT order_no, typeof(order_no), created_by, typeof(created_by) "
            "FROM orders ORDER BY rowid"
        ).fetchall()
        actual_lines = check.execute(
            "SELECT id, order_no, typeof(order_no), sku, typeof(sku), boxes, "
            "typeof(boxes) FROM order_lines ORDER BY id"
        ).fetchall()
    assert actual_headers == headers
    assert actual_lines == lines


@pytest.mark.parametrize("field", ["order_no", "created_by", "sku"])
@pytest.mark.parametrize(
    "bad", [19, 12, b"A", b"buyer", None, "", "\t", "\u3000", "\ud800"]
)
def test_invalid_order_text_cannot_create_or_replay(
    tmp_path: Path, field: str, bad: str
) -> None:
    # Parametrization deliberately supplies values outside the annotated contract.
    db = tmp_path / "request.db"
    init_order_schema(db)
    key = bad if field == "order_no" else "19"
    creator = bad if field == "created_by" else "buyer"
    sku = bad if field == "sku" else "A"
    lines = [OrderLineInput("first", 2), OrderLineInput(sku, 1)]
    for writer in (save_replenishment_order_atomic, submit_order_idempotent_sqlite):
        with pytest.raises(ValueError, match=field):
            writer(db, key, creator, lines)
        _assert_raw_text_rows(db, [], [])

    valid = [OrderLineInput("first", 2), OrderLineInput("A", 1)]
    assert submit_order_idempotent_sqlite(db, "19", "buyer", valid).created is True
    if field == "order_no":
        for reader in (read_persisted_order_snapshot, read_persisted_order_detail):
            with pytest.raises(ValueError, match="order_no"):
                reader(db, key)
    for writer in (save_replenishment_order_atomic, submit_order_idempotent_sqlite):
        with pytest.raises(ValueError, match=field):
            writer(db, key, creator, lines)
        _assert_raw_text_rows(
            db,
            [("19", "text", "buyer", "text")],
            [
                (1, "19", "text", "first", "text", 2, "integer"),
                (2, "19", "text", "A", "text", 1, "integer"),
            ],
        )


@pytest.mark.parametrize(
    ("creator", "creator_type", "sku", "sku_type", "requested_by", "requested_sku"),
    [
        ("buyer", "text", b"A", "blob", "buyer", "b'A'"),
        (b"buyer", "blob", "A", "text", "b'buyer'", "A"),
        (12, "integer", "A", "text", "12", "A"),
        ("buyer", "text", 12, "integer", "buyer", "12"),
        ("\t", "text", "A", "text", "buyer", "A"),
        ("buyer", "text", "\t", "text", "buyer", "A"),
        (None, "null", "A", "text", "None", "A"),
        ("buyer", "text", None, "null", "buyer", "None"),
    ],
)
def test_invalid_stored_text_blocks_both_readers_and_replay(
    tmp_path: Path,
    creator: object,
    creator_type: str,
    sku: object,
    sku_type: str,
    requested_by: str,
    requested_sku: str,
) -> None:
    db = tmp_path / "stored.db"
    with closing(sqlite3.connect(db, isolation_level=None)) as seed:
        if "blob" in (creator_type, sku_type):
            init_order_schema(db)
            seed.execute("PRAGMA foreign_keys = ON")
        else:
            # Preserve integers and NULL even if the normal schema would not.
            seed.executescript(
                """
                CREATE TABLE orders (order_no TEXT PRIMARY KEY, created_by);
                CREATE TABLE order_lines (id INTEGER PRIMARY KEY, order_no TEXT, sku, boxes);
                """
            )
        seed.execute("INSERT INTO orders VALUES ('o', ?)", (creator,))
        seed.execute("INSERT INTO order_lines VALUES (1, 'o', ?, 1)", (sku,))

    def verify_unchanged() -> None:
        _assert_raw_text_rows(
            db,
            [("o", "text", creator, creator_type)],
            [(1, "o", "text", sku, sku_type, 1, "integer")],
        )

    verify_unchanged()
    for reader in (read_persisted_order_snapshot, read_persisted_order_detail):
        with pytest.raises(ValueError):
            reader(db, "o")
        verify_unchanged()
    with pytest.raises(ValueError):
        submit_order_idempotent_sqlite(
            db, "o", requested_by, [OrderLineInput(requested_sku, 1)]
        )
    verify_unchanged()


@pytest.mark.parametrize("numeric_header", [True, False])
def test_sql_equality_does_not_validate_stored_order_numbers(
    tmp_path: Path, numeric_header: bool
) -> None:
    db = tmp_path / "keys.db"
    with closing(sqlite3.connect(db, isolation_level=None)) as seed:
        # A NUMERIC column can match the string parameter '19' to integer 19.
        seed.execute(
            "CREATE TABLE orders (order_no NUMERIC PRIMARY KEY, created_by TEXT)"
            if numeric_header
            else "CREATE TABLE orders (order_no TEXT PRIMARY KEY, created_by TEXT)"
        )
        seed.executescript(
            """
            CREATE TABLE order_lines (id INTEGER PRIMARY KEY, order_no NUMERIC, sku, boxes);
            INSERT INTO orders VALUES ('19', 'buyer');
            INSERT INTO order_lines VALUES (1, 19, 'A', 1);
            """
        )
    for reader in (read_persisted_order_snapshot, read_persisted_order_detail):
        with pytest.raises(ValueError, match="order_no"):
            reader(db, "19")
    with pytest.raises(ValueError, match="order_no"):
        submit_order_idempotent_sqlite(db, "19", "buyer", [OrderLineInput("A", 1)])
    _assert_raw_text_rows(
        db,
        [(19, "integer", "buyer", "text")]
        if numeric_header
        else [("19", "text", "buyer", "text")],
        [(1, 19, "integer", "A", "text", 1, "integer")],
    )


@pytest.mark.parametrize(
    ("key", "creator", "sku"),
    [("o", "b'buyer'", "b'A'"), (" 订单🧾 ", " 采购人 ", " 茶🍵 "), ("19", "12", "12")],
)
def test_real_text_round_trips_without_normalization(
    tmp_path: Path, key: str, creator: str, sku: str
) -> None:
    db = tmp_path / "text.db"
    init_order_schema(db)
    lines = [OrderLineInput(sku, 1), OrderLineInput("B", 2)]
    for created in (True, False):
        receipt = submit_order_idempotent_sqlite(db, key, creator, lines)
        assert receipt.created is created
        assert (receipt.order_no, receipt.created_by) == (key, creator)
        assert receipt.lines == ((sku, 1), ("B", 2))
        assert read_persisted_order_detail(db, key) == (creator, [(sku, 1), ("B", 2)])
        assert read_persisted_order_snapshot(db, key) == (True, [(sku, 1), ("B", 2)])
        _assert_raw_text_rows(
            db,
            [(key, "text", creator, "text")],
            [
                (1, key, "text", sku, "text", 1, "integer"),
                (2, key, "text", "B", "text", 2, "integer"),
            ],
        )


def _assert_order_rows(
    db: Path,
    headers: list[tuple[str, str]],
    lines: list[tuple[str, str, object, str]],
) -> None:
    with closing(sqlite3.connect(db)) as check:
        actual_headers = check.execute(
            "SELECT order_no, created_by FROM orders ORDER BY order_no"
        ).fetchall()
        actual_lines = check.execute(
            "SELECT order_no, sku, boxes, typeof(boxes) FROM order_lines ORDER BY id"
        ).fetchall()
    assert actual_headers == headers
    assert actual_lines == lines


@pytest.mark.parametrize("raw", ["true", "1.5", "1.0", '"1"', "0", "-1", "1000001"])
def test_invalid_boxes_cannot_create_or_replay_an_order(
    tmp_path: Path, raw: str
) -> None:
    db = tmp_path / "invalid.db"
    init_order_schema(db)
    # Simulate a caller passing decoded JSON directly to the annotated dataclass.
    invalid = [OrderLineInput("A", json.loads(raw))]
    with pytest.raises(ValueError, match="boxes"):
        submit_order_idempotent_sqlite(db, "p", "buyer", invalid)
    _assert_order_rows(db, [], [])

    first = submit_order_idempotent_sqlite(db, "p", "buyer", [OrderLineInput("A", 1)])
    assert first.created is True and first.lines == (("A", 1),)
    with pytest.raises(ValueError, match="boxes"):
        submit_order_idempotent_sqlite(db, "p", "buyer", invalid)
    _assert_order_rows(db, [("p", "buyer")], [("p", "A", 1, "integer")])


@pytest.mark.parametrize(
    ("stored", "storage"),
    [(1.5, "real"), ("bad", "text"), (0, "integer"), (1_000_001, "integer")],
)
def test_invalid_stored_boxes_block_readback_and_replay(
    tmp_path: Path, stored: object, storage: str
) -> None:
    db = tmp_path / "inconsistent.db"
    # Deliberately allow malformed values independently of init_order_schema.
    with closing(sqlite3.connect(db, isolation_level=None)) as seed:
        seed.executescript(
            """
            CREATE TABLE orders (order_no TEXT PRIMARY KEY, created_by TEXT NOT NULL);
            CREATE TABLE order_lines (
                id INTEGER PRIMARY KEY, order_no TEXT REFERENCES orders(order_no),
                sku TEXT NOT NULL, boxes INTEGER NOT NULL
            );
            INSERT INTO orders VALUES ('p', 'buyer');
            """
        )
        seed.execute("INSERT INTO order_lines VALUES (1, 'p', 'A', ?)", (stored,))
    _assert_order_rows(db, [("p", "buyer")], [("p", "A", stored, storage)])
    with pytest.raises(ValueError, match="boxes"):
        read_persisted_order_snapshot(db, "p")
    with pytest.raises(ValueError, match="boxes"):
        read_persisted_order_detail(db, "p")
    with pytest.raises(ValueError, match="boxes"):
        submit_order_idempotent_sqlite(db, "p", "buyer", [OrderLineInput("A", 1)])
    _assert_order_rows(db, [("p", "buyer")], [("p", "A", stored, storage)])


def test_order_submission_never_adopts_orphan_lines(tmp_path: Path) -> None:
    db = tmp_path / "orphan.db"
    with closing(sqlite3.connect(db, isolation_level=None)) as seed:
        seed.executescript(
            """
            PRAGMA foreign_keys = OFF;
            CREATE TABLE orders (order_no TEXT PRIMARY KEY, created_by TEXT NOT NULL);
            CREATE TABLE order_lines (
                id INTEGER PRIMARY KEY, order_no TEXT REFERENCES orders(order_no),
                sku TEXT NOT NULL, boxes INTEGER NOT NULL CHECK (boxes > 0)
            );
            INSERT INTO order_lines VALUES (1, 'p', 'A', 1.5);
            """
        )
    with pytest.raises(ValueError, match="orphan"):
        submit_order_idempotent_sqlite(db, "p", "buyer", [OrderLineInput("A", 1)])
    _assert_order_rows(db, [], [("p", "A", 1.5, "real")])


def test_concurrent_order_replay_requires_same_creator_and_ordered_lines(
    tmp_path: Path,
) -> None:
    db = tmp_path / "race.db"
    init_order_schema(db)
    lines = (OrderLineInput("A", 1), OrderLineInput("B", 1_000_000))
    barrier = Barrier(2, timeout=5)

    def compete() -> bool:
        _assert_order_rows(db, [], [])
        barrier.wait()
        result = submit_order_idempotent_sqlite(db, "p", "buyer", lines)
        assert result.order_no == "p" and result.created_by == "buyer"
        assert result.lines == (("A", 1), ("B", 1_000_000))
        assert all(type(boxes) is int for _, boxes in result.lines)
        return result.created

    with ThreadPoolExecutor(max_workers=2) as pool:
        attempts = [pool.submit(compete) for _ in range(2)]
        assert sorted(attempt.result() for attempt in attempts) == [False, True]

    for creator, payload in (
        ("other", lines),
        ("buyer", (OrderLineInput("A", 2), lines[1])),
        ("buyer", lines[::-1]),
    ):
        with pytest.raises(IdempotencyConflictError):
            submit_order_idempotent_sqlite(db, "p", creator, payload)
        _assert_order_rows(
            db,
            [("p", "buyer")],
            [("p", "A", 1, "integer"), ("p", "B", 1_000_000, "integer")],
        )


@pytest.mark.parametrize("changed", [OrderLineInput("A", 2), OrderLineInput("B", 1)])
def test_persist_and_compare_one_payload_snapshot(
    tmp_path: Path, changed: OrderLineInput
) -> None:
    class ChangingLines(list[OrderLineInput]):
        def __iter__(self) -> Iterator[OrderLineInput]:
            snapshot = list(super().__iter__())
            self[:] = [changed]
            return iter(snapshot)

    db = tmp_path / "mutable.db"
    init_order_schema(db)
    source = ChangingLines([OrderLineInput("A", 1)])
    receipt = submit_order_idempotent_sqlite(db, "m", "buyer", source)
    assert receipt.lines == (("A", 1),)
    assert source[0] == changed
    assert read_persisted_order_detail(db, "m") == ("buyer", [("A", 1)])
    with pytest.raises(IdempotencyConflictError):
        submit_order_idempotent_sqlite(db, "m", "buyer", source)
    _assert_order_rows(db, [("m", "buyer")], [("m", "A", 1, "integer")])


def test_stock_race_and_multi_line_rollback(tmp_path: Path) -> None:
    db = tmp_path / "stock.db"
    with closing(sqlite3.connect(db, isolation_level=None)) as conn:
        conn.execute(
            "CREATE TABLE inventory(sku TEXT PRIMARY KEY, available INTEGER NOT NULL CHECK(available >= 0))"
        )
        conn.execute("CREATE TABLE reservations(request_id TEXT PRIMARY KEY)")
        conn.execute("INSERT INTO inventory VALUES ('A',5),('B',3)")
    barrier = Barrier(2, timeout=5)

    def compete(key: str) -> bool:
        with closing(sqlite3.connect(db)) as reader:
            assert reader.execute(
                "SELECT available FROM inventory WHERE sku='A'"
            ).fetchone() == (5,)
        barrier.wait()  # Both have seen five before either write.
        try:
            reserve_inventory(db, key, [OrderLineInput("A", 4)])
        except InsufficientStockError:
            return False
        return True

    with ThreadPoolExecutor(max_workers=2) as pool:
        won = list(pool.map(compete, ("first", "second")))
    assert won.count(True) == 1
    winner = ("first", "second")[won.index(True)]
    with pytest.raises(InsufficientStockError):
        reserve_inventory(db, "third", [OrderLineInput("B", 2), OrderLineInput("A", 2)])
    with closing(sqlite3.connect(db)) as check:
        assert check.execute("SELECT * FROM inventory ORDER BY sku").fetchall() == [
            ("A", 1),
            ("B", 3),
        ]
        assert check.execute("SELECT * FROM reservations").fetchall() == [(winner,)]
    reserve_inventory(db, "third", [OrderLineInput("B", 2)])
    with pytest.raises(sqlite3.IntegrityError):
        reserve_inventory(db, "third", [OrderLineInput("B", 1)])
    with closing(sqlite3.connect(db)) as final:
        assert final.execute("SELECT * FROM inventory ORDER BY sku").fetchall() == [
            ("A", 1),
            ("B", 1),
        ]
        assert final.execute("SELECT count(*) FROM reservations").fetchone() == (2,)


def test_confirm_only_reviewed_candidates_in_current_scope(tmp_path: Path) -> None:
    db = tmp_path / "review.db"
    init_order_schema(db)
    allowed = {"A"}
    reviewers = {"li"}
    rows = ['{"sku":"A","boxes":100}']
    report = process_ai_extraction_candidates(rows, allowed_skus=allowed)
    assert report.requires_human_confirmation
    preview = ReviewRequest("north", "r7", report)

    def submit(
        approved: ReviewRequest | None,
        actor: str = "li",
        request: ReviewRequest = preview,
    ) -> bool:
        return submit_reviewed_extraction(
            db,
            request,
            current_store="north",
            actor=actor,
            reviewers=reviewers,
            allowed_skus=allowed,
            approved=approved,
        ).created

    changed = process_ai_extraction_candidates(
        ['{"sku":"A","boxes":101}'], allowed_skus=allowed
    )
    for approval in (
        None,
        replace(preview, store="south"),
        replace(preview, order_no="r8"),
        replace(preview, report=changed),
    ):
        with pytest.raises(PermissionError):
            submit(approval)
    with pytest.raises(PermissionError):
        submit(preview, "model")
    with pytest.raises(PermissionError):
        submit(preview, request=replace(preview, report=changed))
    reviewers.clear()
    with pytest.raises(PermissionError):
        submit(preview)
    reviewers.add("li")
    mixed = replace(
        preview,
        report=process_ai_extraction_candidates([*rows, ""], allowed_skus=allowed),
    )
    with pytest.raises(ValueError):
        submit(mixed, request=mixed)
    allowed.clear()
    with pytest.raises(PermissionError):
        submit(preview)
    with closing(sqlite3.connect(db)) as check:
        assert check.execute("SELECT count(*) FROM orders").fetchone() == (0,)
        assert check.execute("SELECT count(*) FROM order_lines").fetchone() == (0,)
    allowed.add("A")
    assert submit(preview) is True
    assert submit(preview) is False
    assert read_persisted_order_detail(db, "r7") == ("li", [("A", 100)])
    with closing(sqlite3.connect(db)) as final:
        assert final.execute("SELECT order_no, created_by FROM orders").fetchall() == [
            ("r7", "li")
        ]
        assert final.execute(
            "SELECT order_no, sku, boxes, typeof(boxes) FROM order_lines"
        ).fetchall() == [("r7", "A", 100, "integer")]
    with pytest.raises(ValueError):
        process_ai_extraction_candidates(
            rows, allowed_skus=allowed, high_risk_write_threshold_boxes=True
        )
