# /// script
# requires-python = ">=3.12"
# dependencies = ["temporalio==1.38.0", "httpx==0.28.1"]
# ///
"""Runs the workflow and its steps. Stop it with Ctrl+C."""

import asyncio
import signal

from temporalio.worker import Worker

from activities import ask_agent, place_order, send_message
from connect import connect
from workflows import CollectQuotes


async def main() -> None:
    client = await connect()
    stop = asyncio.Event()
    for name in (signal.SIGINT, signal.SIGTERM):
        asyncio.get_running_loop().add_signal_handler(name, stop.set)
    async with Worker(
        client,
        task_queue="collect-quotes",
        workflows=[CollectQuotes],
        activities=[send_message, ask_agent, place_order],
    ):
        print("worker is running", flush=True)
        await stop.wait()


if __name__ == "__main__":
    asyncio.run(main())
