"""The process: which steps run, in which order, and what it waits for."""

import asyncio
from datetime import timedelta

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from activities import Order, check_stock, place_order


@workflow.defn
class Reorder:
    @workflow.run
    async def run(self, item: str) -> str:
        stock = await workflow.execute_activity(
            check_stock, item, start_to_close_timeout=timedelta(seconds=10)
        )
        await asyncio.sleep(30)  # can be weeks, no program has to run meanwhile
        return await workflow.execute_activity(
            place_order,
            Order(item, 10 - stock),
            start_to_close_timeout=timedelta(seconds=10),
        )
