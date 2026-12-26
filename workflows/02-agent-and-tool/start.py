# /// script
# requires-python = ">=3.12"
# dependencies = ["temporalio==1.38.0", "mcp==1.30.0"]
# ///
"""Start a run: python start.py https://prokube.ai"""

import asyncio
import sys
import uuid

from connect import connect

from workflows import SummarizePage


async def main(url: str) -> None:
    client = await connect()
    run_id = f"summarize-{uuid.uuid4().hex[:8]}"
    await client.start_workflow(
        SummarizePage.run, url, id=run_id, task_queue="summarize-page"
    )
    print(f"started {run_id}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
