"""Sign in to Temporal: as the pod this runs in, or as yourself on your own computer."""

import asyncio
import os
import subprocess
from pathlib import Path

from temporalio.client import Client

IN_A_POD = "TEMPORAL_TOKEN_FILE" in os.environ


def token() -> str:
    """Return a valid token. Kubernetes renews the pod's, pk renews yours."""
    if IN_A_POD:
        return Path(os.environ["TEMPORAL_TOKEN_FILE"]).read_text(encoding="utf-8")
    return subprocess.check_output(["pk", "auth", "token"], text=True).strip()


async def get_temporal_client() -> Client:
    """Connect to the workspace's Temporal namespace."""
    client = await Client.connect(
        os.environ["TEMPORAL_ADDRESS"],
        namespace=os.environ["TEMPORAL_NAMESPACE"],
        api_key=token(),
        tls=not IN_A_POD,
    )

    def renew() -> None:
        asyncio.get_running_loop().call_later(30, renew)
        client.api_key = token()

    asyncio.get_running_loop().call_later(30, renew)
    return client
