"""The steps: normal Python that may be slow or fail.

Temporal can run a step twice. Real ones pass an ID that stays the same, so that the
other system ignores the second call, see ask_agent in 02-agent-and-tool.
"""

from dataclasses import dataclass

from temporalio import activity


@dataclass
class Order:
    item: str
    amount: int


@activity.defn
async def send_order(order: Order) -> str:
    return f"ordered {order.amount} x {order.item}"


@activity.defn
async def add_to_stock(delivery: Order) -> None:
    print(f"{delivery.amount} x {delivery.item} added to the stock", flush=True)
