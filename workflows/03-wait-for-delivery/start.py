# /// script
# requires-python = ">=3.12"
# dependencies = ["temporalio==1.38.0"]
# ///
"""Order something and don't wait for the delivery: python start.py screws 7"""

import asyncio
import sys

from activities import Order
from connect import connect

from workflows import OrderItem


async def main(item: str, amount: str) -> None:
    client = await connect()
    run = await client.start_workflow(
        OrderItem.run,
        Order(item, int(amount)),
        id=f"order-{item}",
        task_queue="order-item",
    )
    print(f"started {run.id}")


if __name__ == "__main__":
    asyncio.run(main(*sys.argv[1:]))
