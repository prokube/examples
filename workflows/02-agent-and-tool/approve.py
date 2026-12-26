# /// script
# requires-python = ">=3.12"
# dependencies = ["temporalio==1.38.0", "mcp==1.30.0"]
# ///
"""Show what a run proposes and decide: python approve.py summarize-1a2b3c4d"""

import asyncio
import sys

from connect import connect

from workflows import SummarizePage


async def main(run_id: str) -> None:
    client = await connect()
    run = client.get_workflow_handle_for(SummarizePage.run, run_id)
    while (proposal := await run.query(SummarizePage.proposal)) is None:
        print("the agent is still working", flush=True)
        await asyncio.sleep(5)
    print(proposal, flush=True)
    answer = await asyncio.to_thread(input, "Save this summary? [y/n] ")
    await run.signal(SummarizePage.approve, answer == "y")
    print(await run.result())


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
