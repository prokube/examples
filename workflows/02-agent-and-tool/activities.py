"""The steps: ask an agent and call a tool, both through Agent Gateway."""

import asyncio
import os
from dataclasses import dataclass

import httpx
from connect import token
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from temporalio import activity
from temporalio.exceptions import ApplicationError

GATEWAY = f"http://{os.environ.get('TEMPORAL_ADDRESS')}/sa"
WORKSPACE = os.environ.get("TEMPORAL_NAMESPACE")


@dataclass
class Question:
    agent: str
    text: str


@dataclass
class Note:
    name: str
    content: str


@activity.defn
async def ask_agent(question: Question) -> str:
    """Send the question over A2A and wait for the agent's answer."""
    info = activity.info()
    message = {
        # The same ID on a retry, so the agent doesn't start twice.
        "messageId": f"{info.workflow_run_id}-{info.activity_id}",
        "role": "ROLE_USER",
        "parts": [{"text": question.text}],
    }
    async with httpx.AsyncClient(timeout=20) as client:

        async def call(method: str, params: dict) -> dict:
            response = await client.post(
                f"{GATEWAY}/a2a/{WORKSPACE}/{question.agent}",
                json={"jsonrpc": "2.0", "id": "1", "method": method, "params": params},
                headers={"Authorization": f"Bearer {token()}", "A2A-Version": "1.0"},
            )
            body = response.raise_for_status().json()
            if "error" in body:
                raise RuntimeError(body["error"]["message"])
            return body["result"]

        no_waiting = {"returnImmediately": True}
        sent = await call(
            "SendMessage", {"message": message, "configuration": no_waiting}
        )
        task = sent["task"]
        while task["status"]["state"] in ("TASK_STATE_SUBMITTED", "TASK_STATE_WORKING"):
            activity.heartbeat()
            await asyncio.sleep(2)
            task = await call("GetTask", {"id": task["id"]})

    state = task["status"]["state"]
    if state != "TASK_STATE_COMPLETED":
        raise ApplicationError(f"The agent ended with {state}", non_retryable=True)
    return "".join(
        part.get("text", "")
        for artifact in task["artifacts"]
        for part in artifact["parts"]
    )


@activity.defn
async def save_note(note: Note) -> None:
    """Call the tool save_note. It replaces a note of the same name, so a retry is safe."""
    url = f"{GATEWAY}/mcp/{WORKSPACE}/markdown-notes-example"
    headers = {"Authorization": f"Bearer {token()}"}
    async with (
        httpx.AsyncClient(headers=headers, timeout=60) as client,
        streamable_http_client(url, http_client=client) as (read, write, _),
        ClientSession(read, write) as session,
    ):
        await session.initialize()
        arguments = {"name": note.name, "content": note.content}
        result = await session.call_tool("save_note", arguments)
    if result.isError:
        raise RuntimeError(result.content[0].text)
