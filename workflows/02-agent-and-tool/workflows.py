"""An agent summarizes a web page, the workflow saves the summary as a note."""

from datetime import timedelta

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from activities import Note, Question, ask_agent, save_note


@workflow.defn
class SummarizePage:
    @workflow.run
    async def run(self, url: str) -> str:
        summary = await workflow.execute_activity(
            ask_agent,
            Question("web-researcher", f"Summarize {url} in three sentences."),
            start_to_close_timeout=timedelta(minutes=30),  # for one attempt
            schedule_to_close_timeout=timedelta(days=1),  # for all attempts
            heartbeat_timeout=timedelta(seconds=30),  # try again if the worker is gone
        )
        await workflow.execute_activity(
            save_note,
            Note(url, summary),
            start_to_close_timeout=timedelta(minutes=1),
            schedule_to_close_timeout=timedelta(days=1),
        )
        return summary
