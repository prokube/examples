"""Play the approver: python approve.py <workflow ID> <proposal>"""

import asyncio
import sys

from connect import connect

from workflows import APPROVERS, Decision, SummarizePageWithApproval


async def main(workflow_id: str, proposal: str) -> None:
    client = await connect()
    run = client.get_workflow_handle_for(SummarizePageWithApproval.run, workflow_id)
    decision = Decision("approve", proposal, name="the Lab", groups=[APPROVERS])
    await run.signal(SummarizePageWithApproval.decide, decision)
    print(await run.result())


if __name__ == "__main__":
    asyncio.run(main(*sys.argv[1:]))
