# /// script
# requires-python = ">=3.12"
# dependencies = ["fastapi==0.168.5", "temporalio==1.38.0", "uvicorn==0.58.0"]
# ///
"""Receives events over HTTP and passes them on to the workflow of example 03."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

import uvicorn
from connect import connect
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, StringConstraints
from temporalio.common import WorkflowIDReusePolicy
from temporalio.exceptions import WorkflowAlreadyStartedError
from temporalio.service import RPCError, RPCStatusCode

Number = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9-]{1,40}$")]


class Order(BaseModel):
    number: Number
    item: str
    amount: int


class Delivery(BaseModel):
    amount: int


@asynccontextmanager
async def lifespan(service: FastAPI) -> AsyncIterator[None]:
    service.state.temporal = await connect()
    yield


app = FastAPI(lifespan=lifespan)


@app.post("/orders")
async def new_order(order: Order) -> dict[str, str]:
    """Start a run. The same order sent again doesn't start a second one."""
    run_id = f"order-{order.number}"
    try:
        await app.state.temporal.start_workflow(
            "OrderItem",  # by name, so this service doesn't need the workflow's code
            {"item": order.item, "amount": order.amount},
            id=run_id,
            task_queue="order-item",
            id_reuse_policy=WorkflowIDReusePolicy.REJECT_DUPLICATE,
        )
    except WorkflowAlreadyStartedError:
        return {"run": run_id, "status": "already known"}
    return {"run": run_id, "status": "started"}


@app.post("/orders/{number}/delivery")
async def delivery(number: Number, event: Delivery) -> dict[str, str]:
    """Tell the waiting run that its delivery has arrived."""
    run_id = f"order-{number}"
    try:
        run = app.state.temporal.get_workflow_handle(run_id)
        await run.signal("delivery", event.amount)
    except RPCError as error:
        if error.status == RPCStatusCode.NOT_FOUND:
            raise HTTPException(404, f"no open order {number}") from error
        raise
    return {"run": run_id, "status": "delivery reported"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
