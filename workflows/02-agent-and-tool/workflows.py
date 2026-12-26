"""An agent summarizes a web page, a person approves, the workflow saves a note."""

import asyncio
from datetime import timedelta

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from activities import Note, Question, ask_agent, save_note


@workflow.defn
class SummarizePage:
    def __init__(self) -> None:
        self.summary: str | None = None
        self.approved: bool | None = None

    @workflow.query
    def proposal(self) -> str | None:
        """What the person approves. None while the agent works."""
        return self.summary

    @workflow.signal
    def approve(self, yes: bool) -> None:
        """The first decision counts, and only once there is something to approve."""
        if self.summary is not None and self.approved is None:
            self.approved = yes

    @workflow.run
    async def run(self, url: str) -> str:
        self.summary = await workflow.execute_activity(
            ask_agent,
            Question("web-researcher", f"Summarize {url} in three sentences."),
            start_to_close_timeout=timedelta(minutes=30),  # for one attempt
            schedule_to_close_timeout=timedelta(days=1),  # for all attempts
            heartbeat_timeout=timedelta(seconds=30),  # try again if the worker is gone
        )
        try:
            await workflow.wait_condition(
                lambda: self.approved is not None, timeout=timedelta(days=14)
            )
        except asyncio.TimeoutError:
            return "nobody decided"
        if not self.approved:
            return "rejected"

        await workflow.execute_activity(
            save_note,
            Note(url, self.summary),
            start_to_close_timeout=timedelta(minutes=1),
            schedule_to_close_timeout=timedelta(days=1),
        )
        return f"saved the summary of {url}"
