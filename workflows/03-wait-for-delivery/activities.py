"""The steps: normal Python that may be slow or fail."""

from dataclasses import dataclass

from temporalio import activity


@dataclass
class Order:
    item: str
    amount: int


@activity.defn
async def send_order(order: Order) -> str:
    # Temporal can run a step twice. This key is the same each time. Send it along, so
    # that the other system ignores the second call.
    info = activity.info()
    key = f"{info.workflow_run_id}-{info.activity_id}"
    return f"ordered {order.amount} x {order.item}, key {key}"


@activity.defn
async def add_to_stock(delivery: Order) -> None:
    print(f"{delivery.amount} x {delivery.item} added to the stock", flush=True)
