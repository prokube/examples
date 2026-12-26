"""Test the process without a cluster and without waiting for days: pytest"""

import asyncio
from datetime import timedelta

from temporalio import activity
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

from activities import Message, Order, Question
from workflows import CollectQuotes, Quote, Request

REQUEST = Request("500 housings", ["alpha", "beta", "gamma"])


async def run(answers: dict[str, int], choice: str | None) -> tuple[str, list[str]]:
    """Run the process with fake steps. Each supplier answers after some days."""
    log = []

    @activity.defn(name="send_message")
    async def send_message(message: Message) -> None:
        log.append(f"to {message.supplier}")

    @activity.defn(name="ask_agent")
    async def ask_agent(question: Question) -> str:
        log.append(question.agent)
        return "fine"

    @activity.defn(name="place_order")
    async def place_order(order: Order) -> str:
        return f"ordered from {order.supplier}"

    # Skips waiting times, so 14 days take less than a second.
    async with await WorkflowEnvironment.start_time_skipping() as env:
        async with Worker(
            env.client,
            task_queue="test",
            workflows=[CollectQuotes],
            activities=[send_message, ask_agent, place_order],
        ):
            handle = await env.client.start_workflow(
                CollectQuotes.run, REQUEST, id="test", task_queue="test"
            )
            for day in range(15):
                for supplier in (s for s, after in answers.items() if after == day):
                    await handle.signal(CollectQuotes.add_quote, Quote(supplier, "hi"))
                await env.sleep(timedelta(days=1))
            if choice:
                await handle.signal(CollectQuotes.choose, "gamma")  # has no offer
                await handle.signal(CollectQuotes.choose, choice)
            return await handle.result(), log


def test_goes_on_without_a_supplier_who_never_answers() -> None:
    result, log = asyncio.run(run({"alpha": 1, "beta": 5}, choice="beta"))
    assert result == "ordered from beta"
    assert log.count("to alpha") == 1
    assert log.count("to beta") == 2  # with a reminder
    assert log.count("to gamma") == 2
    assert log.count("quote-reader") == 2
    assert log[-1] == "quote-advisor"


def test_ends_if_no_supplier_answers() -> None:
    result, log = asyncio.run(run({}, choice=None))
    assert result == "no supplier has answered"
    assert "quote-advisor" not in log


def test_orders_nothing_without_a_decision() -> None:
    result, _ = asyncio.run(run({"alpha": 1}, choice=None))
    assert result == "nobody has decided"
