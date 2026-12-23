"""Test the process without a cluster: pytest"""

import asyncio
from datetime import timedelta

from activities import Order
from temporalio import activity
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

from workflows import OrderItem


async def run(delivered: int | None) -> tuple[str, list[Order]]:
    """Run the workflow with fake steps and return its result and the new stock."""
    stock = []

    @activity.defn(name="place_order")
    async def place_order(_: Order) -> str:
        return "ordered"

    @activity.defn(name="add_to_stock")
    async def add_to_stock(delivery: Order) -> None:
        stock.append(delivery)

    # Skips waiting times, so 14 days take less than a second.
    async with await WorkflowEnvironment.start_time_skipping() as env:
        async with Worker(
            env.client,
            task_queue="test",
            workflows=[OrderItem],
            activities=[place_order, add_to_stock],
        ):
            handle = await env.client.start_workflow(
                OrderItem.run, Order("screws", 7), id="test", task_queue="test"
            )
            await env.sleep(timedelta(days=1))
            if delivered is not None:
                await handle.signal(OrderItem.delivery, delivered)
            return await handle.result(), stock


def test_adds_the_delivery_to_the_stock() -> None:
    result, stock = asyncio.run(run(delivered=5))
    assert result == "received 5 of 7 x screws"
    assert stock == [Order("screws", 5)]


def test_gives_up_after_14_days() -> None:
    result, stock = asyncio.run(run(delivered=None))
    assert result == "screws not delivered"
    assert not stock
