"""An agent summarizes a web page, a person approves, the workflow saves the note."""

import asyncio
import hashlib
from dataclasses import dataclass
from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from activities import Note, Question, ask_agent, save_note
    from notify import notify

APPROVERS = "note-approvers"  # a group in Keycloak


@dataclass
class Decision:
    """Agent Gateway adds the name and groups of the person who is signed in."""

    decision: str
    proposal: str
    name: str
    groups: list[str]


@workflow.defn
class SummarizePageWithApproval:
    def __init__(self) -> None:
        self.proposal: str | None = None
        self.decision: Decision | None = None

    @workflow.signal
    def decide(self, decision: Decision) -> None:
        """Take the first decision about this text by someone who may decide."""
        if (
            self.decision is None
            and decision.proposal == self.proposal
            and APPROVERS in decision.groups
        ):
            self.decision = decision

    @workflow.run
    async def run(self, url: str) -> str:
        summary = await workflow.execute_activity(
            ask_agent,
            Question("web-researcher", f"Summarize {url} in three sentences."),
            start_to_close_timeout=timedelta(minutes=30),
            heartbeat_timeout=timedelta(seconds=30),
            retry_policy=RetryPolicy(maximum_attempts=3),
        )

        # The approval counts for exactly this text.
        self.proposal = hashlib.sha256(summary.encode()).hexdigest()[:16]
        await workflow.execute_activity(
            notify,
            f"Save this note about {url}?\n{summary}\n"
            f"python approve.py {workflow.info().workflow_id} {self.proposal}",
            start_to_close_timeout=timedelta(minutes=1),
        )
        try:
            await workflow.wait_condition(
                lambda: self.decision is not None, timeout=timedelta(days=14)
            )
        except asyncio.TimeoutError:
            return "nobody decided"
        if self.decision.decision != "approve":
            return f"rejected by {self.decision.name}"

        await workflow.execute_activity(
            save_note,
            Note(url, summary),
            start_to_close_timeout=timedelta(minutes=1),
            retry_policy=RetryPolicy(maximum_attempts=3),
        )
        return f"saved, approved by {self.decision.name}"
