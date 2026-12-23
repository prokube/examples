"""Tell people that a decision is needed."""

from temporalio import activity


@activity.defn
async def notify(text: str) -> None:
    """Replace this with a message to Teams, a mail or a call to your own app."""
    print(text, flush=True)
