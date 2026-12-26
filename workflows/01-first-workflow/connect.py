"""Sign in to Temporal with the identity of the pod this runs in."""

import asyncio
import os
from pathlib import Path

from temporalio.client import Client


def token() -> str:
    """Return the pod's current token. Kubernetes renews the file."""
    if api_key := os.environ.get("TEMPORAL_API_KEY"):  # on your own computer
        return api_key
    return Path(os.environ["TEMPORAL_TOKEN_FILE"]).read_text(encoding="utf-8")


async def connect() -> Client:
    """Connect to the workspace's Temporal namespace."""
    client = await Client.connect(
        os.environ["TEMPORAL_ADDRESS"],
        namespace=os.environ["TEMPORAL_NAMESPACE"],
        api_key=token(),
        tls="TEMPORAL_API_KEY" in os.environ,
    )

    def renew() -> None:
        asyncio.get_running_loop().call_later(60, renew)
        client.api_key = token()

    renew()
    return client
