# /// script
# requires-python = ">=3.12"
# dependencies = ["temporalio==1.38.0", "httpx==0.28.1"]
# ///
"""Ask three suppliers for a quote: python start.py "500 aluminium housings" """

import asyncio
import sys
import uuid

from connect import connect
from workflows import CollectQuotes, Request

SUPPLIERS = ["alpha", "beta", "gamma"]


async def main(item: str) -> None:
    client = await connect()
    run_id = f"quotes-{uuid.uuid4().hex[:8]}"
    await client.start_workflow(
        CollectQuotes.run,
        # Seconds, to try it out. Without them, it is 3 and 14 days.
        Request(item, SUPPLIERS, remind_after=60, give_up_after=180),
        id=run_id,
        task_queue="collect-quotes",
    )
    print(f"started {run_id}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
