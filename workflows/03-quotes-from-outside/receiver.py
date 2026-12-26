# /// script
# requires-python = ">=3.12"
# dependencies = ["fastapi==0.168.5", "temporalio==1.38.0", "uvicorn==0.58.0"]
# ///
"""Receives requests and quotes over HTTP and passes them on to the process of 02."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StringConstraints
from temporalio.common import WorkflowIDReusePolicy
from temporalio.exceptions import WorkflowAlreadyStartedError
from temporalio.service import RPCError, RPCStatusCode

from connect import connect

Name = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9-]{1,40}$")]


class Request(BaseModel):
    number: Name
    item: Annotated[str, StringConstraints(min_length=1, max_length=200)]
    suppliers: Annotated[list[Name], Field(min_length=1, max_length=10)]


class Quote(BaseModel):
    supplier: Name
    text: Annotated[str, StringConstraints(min_length=1, max_length=20_000)]


@asynccontextmanager
async def lifespan(service: FastAPI) -> AsyncIterator[None]:
    service.state.temporal = await connect()
    yield


app = FastAPI(lifespan=lifespan, max_body_size=100_000)


@app.post("/requests")
async def new_request(request: Request) -> dict[str, str]:
    """Start a run. The same request sent again doesn't start a second one."""
    workflow_id = f"quotes-{request.number}"
    try:
        await app.state.temporal.start_workflow(
            "CollectQuotes",  # by name, so this service doesn't need the workflow's code
            {"item": request.item, "suppliers": request.suppliers},
            id=workflow_id,
            task_queue="collect-quotes",
            id_reuse_policy=WorkflowIDReusePolicy.REJECT_DUPLICATE,
        )
    except WorkflowAlreadyStartedError:
        return {"run": workflow_id, "status": "already known"}
    return {"run": workflow_id, "status": "started"}


@app.post("/requests/{number}/quotes")
async def new_quote(number: Name, quote: Quote) -> dict[str, str]:
    """Pass a quote on to the run that waits for it."""
    workflow_id = f"quotes-{number}"
    run = app.state.temporal.get_workflow_handle(workflow_id)
    try:
        if (await run.describe()).close_time:
            raise HTTPException(409, f"request {number} is already closed")
        await run.signal("add_quote", quote.model_dump())
    except RPCError as error:
        if error.status == RPCStatusCode.NOT_FOUND:
            # 5xx, because many senders don't try again after a 4xx.
            raise HTTPException(503, f"no open request {number}") from error
        raise
    return {"run": workflow_id, "status": "quote received"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
