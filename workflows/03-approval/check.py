"""Before you deploy a change: would the open runs continue with the new code?"""

import asyncio

from connect import connect
from temporalio.worker import Replayer

from workflows import SummarizePageWithApproval

OPEN = (
    "TaskQueue = 'summarize-page-approved' AND WorkflowType = 'SummarizePageWithApproval' "
    "AND ExecutionStatus = 'Running'"
)


async def main() -> None:
    client = await connect()
    results = await Replayer(workflows=[SummarizePageWithApproval]).replay_workflows(
        client.list_workflows(OPEN).map_histories(), raise_on_replay_failure=False
    )
    for run_id, failure in results.replay_failures.items():
        print(f"run {run_id} would get stuck: {failure}")
    if not results.replay_failures:
        print("all open runs would continue")


if __name__ == "__main__":
    asyncio.run(main())
