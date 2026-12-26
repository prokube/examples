# /// script
# requires-python = ">=3.12"
# dependencies = ["temporalio==1.38.0"]
# ///
"""Start one run and wait for its result: python start.py screws"""

import asyncio
import sys

from connect import connect

from workflows import Reorder


async def main(item: str) -> None:
    client = await connect()
    # A second run for the same item can't start while the first one is open. Set
    # id_reuse_policy to refuse it after that, too, for example for the same e-mail.
    run = await client.start_workflow(
        Reorder.run, item, id=f"reorder-{item}", task_queue="reorder"
    )
    print(f"started {run.id}")
    print(await run.result())


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
