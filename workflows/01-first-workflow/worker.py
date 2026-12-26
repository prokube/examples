# /// script
# requires-python = ">=3.12"
# dependencies = ["temporalio==1.38.0"]
# ///
"""Runs the workflow and its steps. Stop it with Ctrl+C."""

import asyncio
import signal

from activities import check_stock, place_order
from connect import connect
from temporalio.worker import Worker

from workflows import Reorder


async def main() -> None:
    client = await connect()
    stop = asyncio.Event()
    for name in (signal.SIGINT, signal.SIGTERM):
        asyncio.get_running_loop().add_signal_handler(name, stop.set)
    async with Worker(
        client,
        task_queue="reorder",
        workflows=[Reorder],
        activities=[check_stock, place_order],
    ):
        print("worker is running", flush=True)
        await stop.wait()


if __name__ == "__main__":
    asyncio.run(main())
