# /// script
# requires-python = ">=3.12"
# dependencies = ["temporalio==1.38.0"]
# ///
"""Report a delivery to the waiting run: python deliver.py screws 7"""

import asyncio
import sys

from connect import connect

from workflows import OrderItem


async def main(item: str, amount: str) -> None:
    client = await connect()
    run = client.get_workflow_handle_for(OrderItem.run, f"order-{item}")
    await run.signal(OrderItem.delivery, int(amount))
    print(await run.result())


if __name__ == "__main__":
    asyncio.run(main(*sys.argv[1:]))
