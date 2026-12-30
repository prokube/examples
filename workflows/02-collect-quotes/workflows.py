"""The process: collect quotes, let agents read and compare them, let a person decide."""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from activities import (
        Message,
        Order,
        Question,
        ask_agent,
        place_order,
        send_message,
    )

DAY = 24 * 60 * 60  # seconds
NOBODY = "nobody"


@dataclass
class Request:
    item: str
    suppliers: list[str]
    remind_after: int = 3 * DAY
    give_up_after: int = 14 * DAY


@dataclass
class Quote:
    supplier: str
    text: str


@dataclass
class Proposal:
    quotes: dict[str, str]  # what each supplier has written
    offers: dict[str, str]  # what the agent has read in it
    recommendation: str


@workflow.defn
class CollectQuotes:
    def __init__(self) -> None:
        self.quotes: dict[str, str] = {}
        self.proposed: Proposal | None = None
        self.choice: str | None = None

    @workflow.run
    async def run(self, request: Request) -> str:
        # All suppliers at the same time, each with its own waiting times.
        answers = await asyncio.gather(
            *(self.get_offer(request, supplier) for supplier in request.suppliers)
        )
        offers = {s: a for s, a in zip(request.suppliers, answers) if a is not None}
        if not offers:
            return "no supplier has answered"

        lines = "\n".join(f"{supplier}: {offer}" for supplier, offer in offers.items())
        recommendation = await self.ask_agent(
            "quote-advisor", f"We need {request.item}. The quotes:\n{lines}"
        )

        quotes = {supplier: self.quotes[supplier] for supplier in offers}
        self.proposed = Proposal(quotes, offers, recommendation)
        if not await self.happens(lambda: self.choice is not None, within=14 * DAY):
            return "nobody has decided"
        if self.choice == NOBODY:
            return "ordered nothing"
        return await workflow.execute_activity(
            place_order,
            Order(self.choice, request.item),
            start_to_close_timeout=timedelta(minutes=1),
            schedule_to_close_timeout=timedelta(days=1),
        )

    async def get_offer(self, request: Request, supplier: str) -> str | None:
        """One supplier: ask, wait, remind, wait, let an agent read the answer."""

        def answered() -> bool:
            return supplier in self.quotes

        await self.send(supplier, f"Please send us a quote for {request.item}.")
        if not await self.happens(answered, within=request.remind_after):
            await self.send(supplier, f"We still need your quote for {request.item}.")
            time_left = request.give_up_after - request.remind_after
            if not await self.happens(answered, within=time_left):
                return None
        return await self.ask_agent("quote-reader", self.quotes[supplier])

    @workflow.signal
    def add_quote(self, quote: Quote) -> None:
        """A supplier has answered. Only the first quote of each supplier counts."""
        self.quotes.setdefault(quote.supplier, quote.text)

    @workflow.query
    def proposal(self) -> Proposal | None:
        """What the person decides about. None while quotes are still coming in."""
        return self.proposed

    @workflow.signal
    def choose(self, supplier: str) -> None:
        """A person has decided. Only the first valid choice counts."""
        if self.proposed is None or self.choice is not None:
            return
        if supplier in (*self.proposed.offers, NOBODY):
            self.choice = supplier

    async def happens(self, condition: Callable[[], bool], within: int) -> bool:
        """Wait until the condition is true, or give up after some seconds."""
        try:
            await workflow.wait_condition(condition, timeout=timedelta(seconds=within))
        except TimeoutError:
            return False
        return True

    async def send(self, supplier: str, text: str) -> None:
        await workflow.execute_activity(
            send_message,
            Message(supplier, text),
            start_to_close_timeout=timedelta(minutes=1),
            schedule_to_close_timeout=timedelta(days=1),
        )

    async def ask_agent(self, agent: str, text: str) -> str:
        return await workflow.execute_activity(
            ask_agent,
            Question(agent, text),
            start_to_close_timeout=timedelta(minutes=30),  # for one attempt
            schedule_to_close_timeout=timedelta(days=1),  # for all attempts
            heartbeat_timeout=timedelta(seconds=30),  # try again if the worker is gone
            retry_policy=RetryPolicy(maximum_interval=timedelta(minutes=10)),
        )
