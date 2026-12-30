"""The steps: write to a supplier, ask an agent in kagent, place the order."""

import asyncio
import os
from dataclasses import dataclass

import httpx
from temporalio import activity
from temporalio.exceptions import ApplicationError

GATEWAY = "http://agentgateway-proxy.agentgateway-system.svc.cluster.local/_platform"
WORKSPACE = os.environ.get("TEMPORAL_NAMESPACE")


@dataclass
class Message:
    supplier: str
    text: str


@dataclass
class Question:
    agent: str
    text: str


@dataclass
class Order:
    supplier: str
    item: str


@activity.defn
async def send_message(message: Message) -> None:
    """Stands in for an e-mail to the supplier."""
    print(f"to {message.supplier}: {message.text}", flush=True)


@activity.defn
async def place_order(order: Order) -> str:
    """Stands in for an order in your ERP system."""
    # Temporal can run a step twice. This key is the same each time, also if somebody
    # resets the run. Send it along, so that the other system ignores the second call.
    info = activity.info()
    key = f"{info.workflow_id}-{info.activity_id}"
    print(f"order to {order.supplier}: {order.item}, key {key}", flush=True)
    return f"ordered {order.item} from {order.supplier}"


def join_text(parts: list[dict]) -> str:
    """The text of a message or artifact without the agent's reasoning."""
    return "".join(
        part.get("text", "")
        for part in parts
        if not part.get("metadata", {}).get("kagent.dev/a2a/thought")
    )


@activity.defn
async def ask_agent(question: Question) -> str:
    """Send the question to kagent over A2A and wait for the agent's answer."""
    info = activity.info()
    failures = info.heartbeat_details[0] if info.heartbeat_details else 0
    message = {
        # If only the worker was gone, the ID stays the same, and the agent doesn't
        # start twice. If the agent has failed, a new ID starts it again.
        "messageId": f"{info.workflow_run_id}-{info.activity_id}-{failures}",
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
        working = ("TASK_STATE_SUBMITTED", "TASK_STATE_WORKING")
        try:
            while task["status"]["state"] in working:
                activity.heartbeat(failures)
                await asyncio.sleep(2)
                task = await call("GetTask", {"id": task["id"]})
        except asyncio.CancelledError:
            # If somebody has ended the run, stop the agent, too. If only the worker
            # stops, let the agent go on: the next worker picks up its answer.
            reason = activity.cancellation_details()
            if reason and (reason.cancel_requested or reason.not_found):
                await call("CancelTask", {"id": task["id"]})
            raise

    state = task["status"]["state"]
    if state != "TASK_STATE_COMPLETED":
        activity.heartbeat(failures + 1)
        reason = join_text(task["status"].get("message", {}).get("parts", []))
        raise ApplicationError(
            f"The agent ended with {state}: {reason}",
            non_retryable=state != "TASK_STATE_FAILED",  # it asks back, for example
        )
    # The agent may write between its tool calls, the last text is its answer.
    texts = [join_text(artifact["parts"]) for artifact in task.get("artifacts", [])]
    answer = next((text for text in reversed(texts) if text), None)
    if not answer:
        raise ApplicationError("The agent gave no answer", non_retryable=True)
    return answer
