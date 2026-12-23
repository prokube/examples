"""Test the process without a cluster: pytest"""

import asyncio
from datetime import timedelta

from activities import Note, Question
from temporalio import activity
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

from workflows import APPROVERS, Decision, SummarizePageWithApproval


async def run(*decisions: Decision) -> tuple[str, list[Note]]:
    """Run the workflow with fake steps and return its result and the saved notes."""
    saved = []

    @activity.defn(name="ask_agent")
    async def ask_agent(_: Question) -> str:
        return "a summary"

    @activity.defn(name="notify")
    async def notify(_: str) -> None:
        pass

    @activity.defn(name="save_note")
    async def save_note(note: Note) -> None:
        saved.append(note)

    # Skips waiting times, so 14 days take less than a second.
    async with await WorkflowEnvironment.start_time_skipping() as env:
        async with Worker(
            env.client,
            task_queue="test",
            workflows=[SummarizePageWithApproval],
            activities=[ask_agent, notify, save_note],
        ):
            handle = await env.client.start_workflow(
                SummarizePageWithApproval.run,
                "https://prokube.ai",
                id="test",
                task_queue="test",
            )
            await env.sleep(timedelta(days=1))
            for decision in decisions:
                await handle.signal(SummarizePageWithApproval.decide, decision)
            return await handle.result(), saved


PROPOSAL = "0974df6ea7ed5b84"  # start of the SHA-256 of "a summary"


def test_saves_after_approval() -> None:
    decision = Decision("approve", PROPOSAL, "Ada", [APPROVERS])
    result, saved = asyncio.run(run(decision))
    assert result == "saved, approved by Ada"
    assert saved == [Note("https://prokube.ai", "a summary")]


def test_ignores_others_and_other_texts() -> None:
    outsider = Decision("approve", PROPOSAL, "Bob", ["other"])
    other_text = Decision("approve", "0000000000000000", "Ada", [APPROVERS])
    result, saved = asyncio.run(run(outsider, other_text))
    assert result == "nobody decided"
    assert not saved
