"""The steps: normal Python that may be slow or fail."""

from dataclasses import dataclass

from temporalio import activity


# Give a step or workflow one input. A dataclass holds several values.
@dataclass
class Order:
    item: str
    amount: int


@activity.defn
async def check_stock(item: str) -> int:
    print(f"checking the stock of {item}", flush=True)
    return 3


@activity.defn
async def place_order(order: Order) -> str:
    if activity.info().attempt == 1:
        raise ConnectionError("The shop is down")  # Temporal tries again
    return f"ordered {order.amount} x {order.item}"
