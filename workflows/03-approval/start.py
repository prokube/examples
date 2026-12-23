"""Start a run and don't wait for it: python start.py https://prokube.ai"""

import asyncio
import sys
import uuid

from connect import connect

from workflows import SummarizePageWithApproval


async def main(url: str) -> None:
    client = await connect()
    run = await client.start_workflow(
        SummarizePageWithApproval.run,
        url,
        id=f"summarize-{uuid.uuid4().hex[:8]}",
        task_queue="summarize-page-approved",
    )
    print(f"started {run.id}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
