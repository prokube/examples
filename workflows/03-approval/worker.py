# /// script
# requires-python = ">=3.12"
# dependencies = ["temporalio==1.38.0", "mcp==1.30.0"]
# ///
"""Runs the workflow and its steps. Stop it with Ctrl+C."""

import asyncio
import signal

from activities import ask_agent, save_note
from connect import connect
from notify import notify
from temporalio.worker import Worker

from workflows import SummarizePageWithApproval


async def main() -> None:
    client = await connect()
    stop = asyncio.Event()
    for name in (signal.SIGINT, signal.SIGTERM):
        asyncio.get_running_loop().add_signal_handler(name, stop.set)
    async with Worker(
        client,
        task_queue="summarize-page-approved",
        workflows=[SummarizePageWithApproval],
        activities=[ask_agent, save_note, notify],
    ):
        print("worker is running", flush=True)
        await stop.wait()


if __name__ == "__main__":
    asyncio.run(main())
