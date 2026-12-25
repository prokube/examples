# /// script
# requires-python = ">=3.12"
# dependencies = ["temporalio==1.38.0"]
# ///
"""Before you deploy a change: would the open runs continue with the new code?"""

import asyncio
import sys

from connect import connect
from temporalio.worker import Replayer

from workflows import OrderItem

OPEN = (
    "TaskQueue = 'order-item' AND WorkflowType = 'OrderItem' "
    "AND ExecutionStatus = 'Running'"
)


async def main() -> bool:
    client = await connect()
    runs = client.list_workflows(OPEN).map_histories()
    replayer = Replayer(workflows=[OrderItem])
    checked = stuck = 0
    async with replayer.workflow_replay_iterator(runs) as results:
        async for result in results:
            checked += 1
            if result.replay_failure:
                stuck += 1
                print(f"{result.history.workflow_id}: {result.replay_failure}")
    print(f"{checked} open runs checked, {stuck} would get stuck")
    return stuck == 0


if __name__ == "__main__":
    sys.exit(0 if asyncio.run(main()) else 1)
