"""HTTP and SQL entry points for the handbook's single-order example."""

from collections.abc import Callable
from typing import Annotated

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import (
    Column,
    Engine,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    insert,
    select,
    update,
)
from sqlalchemy.orm import Session

from examples.patterns.security_and_web import (
    OrderResourceState,
    OrderUpdateRequest,
    evaluate_order_update_request,
)

schema = MetaData()
orders = Table(
    "orders",
    schema,
    Column("id", Integer, primary_key=True),
    Column("version", Integer, nullable=False),
    Column("boxes", Integer, nullable=False),
    Column("last_key", String(32)),
    Column("last_expected", Integer),
)
changes = Table(
    "changes",
    schema,
    Column("request_key", String(32), primary_key=True),
    Column("order_id", ForeignKey("orders.id"), nullable=False),
    Column("boxes", Integer, nullable=False),
)


class Update(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    boxes: int = Field(ge=1, le=1_000_000)
    expected_version: int = Field(ge=1)


class Receipt(BaseModel):
    boxes: int
    version: int


def create_app(engine: Engine, after_read: Callable[[], None]) -> FastAPI:
    """One authorized order, one caller, only the most recent reply replayable."""
    app = FastAPI()

    @app.put("/orders/1", response_model=Receipt)
    def submit(
        body: Update,
        idempotency_key: Annotated[str, Header(pattern="^[a-z0-9]{1,32}$")],
        if_match: Annotated[list[str] | None, Header()] = None,
    ) -> dict[str, int | str]:
        with Session(engine) as session, session.begin():
            row = session.execute(select(orders).where(orders.c.id == 1)).one()
            after_read()
            current = OrderResourceState(
                "1",
                f'"v{row.version}"',
                row.version,
                row.boxes,
                row.last_key,
                row.boxes,
                row.last_expected,
            )
            decision = evaluate_order_update_request(
                current,
                OrderUpdateRequest(
                    body.boxes,
                    ",".join(if_match) if if_match else None,
                    body.expected_version,
                    idempotency_key,
                ),
            )
            if decision.status_code != 200:
                raise HTTPException(decision.status_code, decision.error_code)
            version = row.version
            if decision.should_write:
                if session.scalar(
                    select(changes.c.order_id).where(
                        changes.c.request_key == idempotency_key
                    )
                ):
                    raise HTTPException(409, "replay_state_changed")
                changed = session.connection().execute(
                    update(orders)
                    .where(orders.c.id == 1, orders.c.version == version)
                    .values(
                        boxes=body.boxes,
                        version=version + 1,
                        last_key=idempotency_key,
                        last_expected=body.expected_version,
                    )
                )
                if changed.rowcount != 1:
                    raise HTTPException(409, "order_version_conflict")
                session.execute(
                    insert(changes).values(
                        request_key=idempotency_key, order_id=1, boxes=body.boxes
                    )
                )
                version += 1
            return {
                "boxes": body.boxes,
                "version": version,
                "internal": idempotency_key,
            }

    return app
