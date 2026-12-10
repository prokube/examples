"""Wait for kagent agents and chat with them through Agent Gateway."""

from __future__ import annotations

import json
import subprocess
import time
import urllib.error
import urllib.request
import uuid


def namespace() -> str:
    """Return the Lab's workspace."""
    with open("/var/run/secrets/kubernetes.io/serviceaccount/namespace") as fh:
        return fh.read().strip()


def _get(resource: str) -> dict:
    result = subprocess.run(
        ["kubectl", "get", resource, "-o", "json", "--ignore-not-found"],
        capture_output=True,
        text=True,
    )
    return (
        json.loads(result.stdout)
        if result.returncode == 0 and result.stdout.strip()
        else {}
    )


def wait_ready(agent: str, timeout: int = 300) -> None:
    """Wait until the agent's latest revision is Ready.

    After a change to its template or egress policy, an agent stays Ready on
    its previous revision until the new one is compiled, so ``kubectl wait``
    alone can return too early.
    """
    time.sleep(3)  # let the controller pick up the change
    deadline = time.monotonic() + timeout
    while True:
        value = _get(f"agents.api.kagent.dev/{agent}")
        status = value.get("status", {})
        ready = any(
            c["type"] == "Ready" and c["status"] == "True"
            for c in status.get("conditions", [])
        )
        if (
            ready
            and status.get("observedGeneration") == value["metadata"]["generation"]
            and status.get("desiredRevision") == status.get("latestSuccessfulRevision")
        ):
            print(f"{agent} is ready")
            return
        if time.monotonic() >= deadline:
            raise RuntimeError(
                f"{agent} not ready after {timeout}s: {status.get('conditions')}"
            )
        time.sleep(3)


def wait_for_mcp_tool(name: str, timeout: int = 300) -> None:
    """Wait until gateway-mcp lists the tool, which takes up to a few minutes."""
    deadline = time.monotonic() + timeout
    while True:
        status = _get("remotemcpservers.api.kagent.dev/gateway-mcp").get("status", {})
        if any(tool["name"] == name for tool in status.get("discoveredTools") or []):
            print(f"gateway-mcp lists {name}")
            return
        if time.monotonic() >= deadline:
            raise RuntimeError(f"gateway-mcp does not list {name} after {timeout}s")
        time.sleep(5)


def ask(agent: str, text: str, *, domain: str, api_key: str, timeout: int = 300) -> str:
    """Start a new conversation with the agent and return its answer."""
    url = f"https://{domain}/svc/a2a/{namespace()}/{agent}"
    payload = {
        "jsonrpc": "2.0",
        "id": "1",
        "method": "SendStreamingMessage",
        "params": {
            "message": {
                "messageId": str(uuid.uuid4()),
                "role": "ROLE_USER",
                "parts": [{"text": text}],
            }
        },
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
            "Authorization": f"Bearer {api_key}",
            "A2A-Version": "1.0",
        },
    )
    # Agent Gateway publishes the route a few seconds after the agent is Ready.
    deadline = time.monotonic() + 60
    while True:
        try:
            response = urllib.request.urlopen(request, timeout=timeout)
            break
        except urllib.error.HTTPError as exc:
            if exc.code not in (404, 502, 503) or time.monotonic() >= deadline:
                raise RuntimeError(
                    f"HTTP {exc.code} from {url} (check that the API key has access to {agent})"
                ) from None
            time.sleep(5)

    artifacts: dict[str, str] = {}
    state = ""
    with response:
        for raw in response:
            line = raw.decode().strip()
            if not line.startswith("data:"):
                continue
            event = json.loads(line[5:])
            if "error" in event:
                raise RuntimeError(f"A2A error: {event['error']}")
            result = event.get("result", {})
            task = result.get("task") or {}
            status = (
                task.get("status") or result.get("statusUpdate", {}).get("status") or {}
            )
            state = status.get("state", state)
            for artifact in task.get("artifacts", []):
                artifacts[artifact.get("artifactId", "")] = _text(artifact)
            update = result.get("artifactUpdate")
            if update:
                artifact = update["artifact"]
                key = artifact.get("artifactId", "")
                previous = artifacts.get(key, "") if update.get("append") else ""
                artifacts[key] = previous + _text(artifact)
    if not state.endswith("COMPLETED"):
        raise RuntimeError(f"{agent} did not complete the task (state {state!r})")
    return "\n".join(artifacts.values()).strip()


def _text(artifact: dict) -> str:
    return "".join(part.get("text", "") for part in artifact.get("parts", []))
