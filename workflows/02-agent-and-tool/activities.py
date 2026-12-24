"""The steps: ask an agent and call a tool, both at their workspace address."""

import asyncio
import os
from dataclasses import dataclass

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from temporalio import activity
from temporalio.exceptions import ApplicationError

GATEWAY = "http://agentgateway-proxy.agentgateway-system.svc.cluster.local/_platform"
WORKSPACE = os.environ.get("TEMPORAL_NAMESPACE")


@dataclass
class Question:
    agent: str
    text: str


@dataclass
class Note:
    name: str
    content: str


def join_text(parts: list[dict]) -> str:
    """The text of a message or artifact without the agent's reasoning."""
    return "".join(
        part.get("text", "")
        for part in parts
        if not part.get("metadata", {}).get("kagent.dev/a2a/thought")
    )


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
                headers={"A2A-Version": "1.0"},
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
        reason = join_text(task["status"].get("message", {}).get("parts", []))
        raise ApplicationError(
            f"The agent ended with {state}: {reason}", non_retryable=True
        )
    # The agent may write between its tool calls, the last text is its answer.
    texts = [join_text(artifact["parts"]) for artifact in task.get("artifacts", [])]
    answer = next((text for text in reversed(texts) if text), None)
    if not answer:
        raise ApplicationError("The agent gave no answer", non_retryable=True)
    return answer


@activity.defn
async def save_note(note: Note) -> None:
    """Call the tool save_note. It replaces a note of the same name, so a retry is safe."""
    url = f"{GATEWAY}/mcp/{WORKSPACE}"
    async with (
        streamable_http_client(url) as (read, write, _),
        ClientSession(read, write) as session,
    ):
        await session.initialize()
        arguments = {"name": note.name, "content": note.content}
        # The name of the MCP server, then the name of the tool.
        result = await session.call_tool("markdown-notes-example_save_note", arguments)
    if result.isError:
        raise RuntimeError(result.content[0].text)
