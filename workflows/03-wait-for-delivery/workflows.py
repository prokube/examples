"""Order an item, wait for its delivery and add it to the stock."""

import asyncio
from datetime import timedelta

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from activities import Order, add_to_stock, place_order


@workflow.defn
class OrderItem:
    def __init__(self) -> None:
        self.delivered: int | None = None

    @workflow.signal
    def delivery(self, amount: int) -> None:
        """Another program reports how much has arrived."""
        self.delivered = amount

    @workflow.run
    async def run(self, order: Order) -> str:
        await workflow.execute_activity(
            place_order, order, start_to_close_timeout=timedelta(seconds=10)
        )
        try:
            await workflow.wait_condition(
                lambda: self.delivered is not None, timeout=timedelta(days=14)
            )
        except asyncio.TimeoutError:
            return f"{order.item} not delivered"

        await workflow.execute_activity(
            add_to_stock,
            Order(order.item, self.delivered),
            start_to_close_timeout=timedelta(seconds=10),
        )
        return f"received {self.delivered} of {order.amount} x {order.item}"
