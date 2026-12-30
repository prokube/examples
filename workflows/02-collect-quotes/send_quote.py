# /// script
# requires-python = ">=3.12"
# dependencies = ["temporalio==1.38.0", "httpx==0.28.1"]
# ///
"""Answer as a supplier: python send_quote.py quotes-1a2b3c4d alpha"""

import asyncio
import sys

from connect import connect
from workflows import CollectQuotes, Quote

QUOTES = {
    "alpha": "Thank you for your request. We can make the 500 housings for EUR 11.80 "
    "each. The tool costs EUR 900 once. You get them three weeks after your order.",
    "beta": "Hello, our price for all 500 is EUR 6,450, freight included. We have a "
    "lot to do at the moment, so please plan nine weeks. Valid until the end of the month.",
    "gamma": "500 pieces: EUR 10.90 each, tool included. We only sell 1,000 or more.",
}


async def main(run_id: str, supplier: str) -> None:
    client = await connect()
    run = client.get_workflow_handle_for(CollectQuotes.run, run_id)
    await run.signal(CollectQuotes.add_quote, Quote(supplier, QUOTES[supplier]))
    print(f"{supplier}: {QUOTES[supplier]}")


if __name__ == "__main__":
    asyncio.run(main(*sys.argv[1:]))
