# /// script
# requires-python = ">=3.12"
# dependencies = ["temporalio==1.38.0", "mcp==1.30.0"]
# ///
"""Start a run and wait for its result: python start.py https://prokube.ai"""

import asyncio
import sys
import uuid

from connect import connect

from workflows import SummarizePage


async def main(url: str) -> None:
    client = await connect()
    run_id = f"summarize-{uuid.uuid4().hex[:8]}"
    print(f"starting {run_id}")
    print(
        await client.execute_workflow(
            SummarizePage.run, url, id=run_id, task_queue="summarize-page"
        )
    )


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
