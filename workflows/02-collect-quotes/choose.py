# /// script
# requires-python = ">=3.12"
# dependencies = ["temporalio==1.38.0", "httpx==0.28.1"]
# ///
"""See the offers of a run and decide: python choose.py quotes-1a2b3c4d"""

import asyncio
import sys

from connect import connect
from workflows import NOBODY, CollectQuotes


async def main(run_id: str) -> None:
    client = await connect()
    run = client.get_workflow_handle_for(CollectQuotes.run, run_id)
    while (proposal := await run.query(CollectQuotes.proposal)) is None:
        print("quotes are still coming in", flush=True)
        await asyncio.sleep(5)

    for supplier, offer in proposal.offers.items():
        print(f"--- {supplier}\n{proposal.quotes[supplier]}\n\nIn short: {offer}\n")
    print(f"--- Recommendation\n{proposal.recommendation}\n", flush=True)

    names = [*proposal.offers, NOBODY]
    choice = ""
    while choice not in names:
        choice = await asyncio.to_thread(input, f"Order from [{'/'.join(names)}]: ")
    await run.signal(CollectQuotes.choose, choice)
    print(await run.result())


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
