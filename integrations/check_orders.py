"""Run the actual ASGI application and observe commits via new DB connections."""

import asyncio
import threading
from concurrent.futures import ThreadPoolExecutor
from unittest import TestCase

import httpx
from sqlalchemy import Engine, insert
from sqlalchemy.exc import IntegrityError

from .orders import changes, create_app, orders, schema


def snapshot(engine: Engine) -> tuple[list[tuple], list[tuple]]:
    with engine.connect() as reader:
        return (
            [
                tuple(row)
                for row in reader.exec_driver_sql(
                    "SELECT id, version, boxes, last_key, last_expected FROM orders"
                )
            ],
            [
                tuple(row)
                for row in reader.exec_driver_sql(
                    "SELECT order_id, request_key, boxes FROM changes ORDER BY request_key"
                )
            ],
        )


def check_constraints(engine: Engine) -> None:
    """Pin the constraint category, then check rollback of the preceding write."""
    mysql = engine.dialect.name == "mysql"
    for order_id, key, expected in [
        (9, "fk", "1452" if mysql else "23503"),
        (1, "first", "1062" if mysql else "23505"),
    ]:
        with TestCase().assertRaises(IntegrityError) as failure:
            with engine.begin() as connection:
                connection.exec_driver_sql("UPDATE orders SET boxes = 99 WHERE id = 1")
                connection.execute(
                    insert(changes).values(order_id=order_id, request_key=key, boxes=99)
                )
        cause = failure.exception.orig
        code = str(cause.args[0]) if mysql else cause.sqlstate
        assert code == expected
        assert snapshot(engine) == ([(1, 2, 6, "first", 1)], [(1, "first", 6)])


def check_duplicate_race(engine: Engine) -> None:
    """Force two real transactions to insert the same primary key."""
    ready = threading.Barrier(2, timeout=10)

    def write() -> str:
        try:
            with engine.begin() as connection:
                ready.wait()
                connection.execute(
                    insert(changes).values(order_id=1, request_key="unique", boxes=5)
                )
            return "committed"
        except IntegrityError as exc:
            if engine.dialect.name == "mysql":
                assert exc.orig.args[0] == 1062
            else:
                assert exc.orig.sqlstate == "23505"
            return "duplicate"

    before, entries = snapshot(engine)
    with ThreadPoolExecutor(max_workers=2) as pool:
        writers = [pool.submit(write) for _ in range(2)]
        assert sorted(job.result() for job in writers) == ["committed", "duplicate"]
    assert snapshot(engine) == (before, [*entries, (1, "unique", 5)])


async def check_http(engine: Engine) -> None:
    schema.create_all(engine)
    with engine.begin() as connection:
        connection.execute(insert(orders).values(id=1, boxes=2, version=1))
    barrier: threading.Barrier | None = None

    def synchronize() -> None:
        if barrier is not None:
            barrier.wait(timeout=10)

    transport = httpx.ASGITransport(app=create_app(engine, synchronize))
    async with httpx.AsyncClient(
        transport=transport, base_url="http://testserver", trust_env=False
    ) as client:

        async def submit(
            key: str,
            boxes: object,
            expected: int = 1,
            tag: str = '"v1"',
            **extra: object,
        ) -> httpx.Response:
            return await client.put(
                "/orders/1",
                headers={"Idempotency-Key": key, "If-Match": tag},
                json={"expected_version": expected, "boxes": boxes, **extra},
            )

        for bad in (True, "6", 6.0, 0, 1_000_001):
            assert (await submit("bad", bad)).status_code == 422
        assert (await submit("bad", 6, internal="secret")).status_code == 422
        assert (await submit("bad", 6, tag='"broken')).status_code == 400
        assert (await submit("bad", 6, tag='W/"v1"')).status_code == 412
        assert (await submit("bad", 6, expected=7)).status_code == 409
        assert snapshot(engine) == ([(1, 1, 2, None, None)], [])

        for _ in range(2):
            response = await submit("first", 6, tag='"v0", "v1"')
            assert response.status_code == 200
            assert response.json() == {"boxes": 6, "version": 2}
            assert snapshot(engine) == ([(1, 2, 6, "first", 1)], [(1, "first", 6)])
        assert (await submit("first", 7)).status_code == 409
        assert (await submit("second", 7, expected=2)).status_code == 412
        assert snapshot(engine) == ([(1, 2, 6, "first", 1)], [(1, "first", 6)])
        check_constraints(engine)

        # Both sessions have read v2 before either conditional update can start.
        barrier = threading.Barrier(2)
        requests = [("left", 8), ("right", 9)]
        responses = await asyncio.gather(
            *(submit(key, qty, 2, '"v2"') for key, qty in requests)
        )
        barrier = None
        codes = [result.status_code for result in responses]
        assert sorted(codes) == [200, 409]
        winner = codes.index(200)
        key, boxes = requests[winner]
        assert responses[winner].json() == {"boxes": boxes, "version": 3}
        assert responses[1 - winner].json() == {"detail": "order_version_conflict"}
        assert (await submit("first", 6)).status_code == 409
        assert snapshot(engine) == (
            [(1, 3, boxes, key, 2)],
            [(1, "first", 6), (1, key, boxes)],
        )
    check_duplicate_race(engine)
