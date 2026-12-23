# Wait for an approval

This example saves the summary from [`02-agent-and-tool`](../02-agent-and-tool/)
only after a person has approved it. Because that can take days, the worker
runs as a Deployment instead of in your Lab.

## Prerequisites

Everything from [`02-agent-and-tool`](../02-agent-and-tool/#prerequisites).

## How it works

[`workflows.py`](./workflows.py) asks for a decision and waits up to 14 days:

```python
self.proposal = hashlib.sha256(summary.encode()).hexdigest()[:16]
await workflow.execute_activity(notify, ...)
await workflow.wait_condition(lambda: self.decision is not None, timeout=timedelta(days=14))
```

It counts a decision only if it is about exactly this text and comes from a
member of the group `APPROVERS`.

People approve where they already work. [`notify.py`](./notify.py) only prints
the request; replace it with a message to Teams or your own app. That app sends
the decision with the token of the person who is signed in:

```text
POST https://<your-prokube-domain>/usr/approvals/<workspace>/<workflow ID>
{"decision": "approve", "proposal": "<proposal>"}
```

Agent Gateway checks the token and adds the person's name and groups.
Whoever can run code in the workspace can send a decision without the gateway,
as [`approve.py`](./approve.py) does for testing. If the people who build a
workflow must not approve its runs, deploy it to a workspace they can't change.

## Deploy

[`worker.yaml`](./worker.yaml) runs the files from this folder in a public
Python image, which installs the packages listed in [`worker.py`](./worker.py)
when it starts. For a workflow you depend on, build an image with the packages
instead.

```bash
kubectl apply -k .
kubectl rollout status deployment/summarize-page
```

The workflow now has its own ServiceAccount, `summarize-page`. Share the agent
and the MCP server with it, too. The button is now called **Manage sharing**,
the rest is as in
[Allow the workflow to use them](../02-agent-and-tool/README.md#allow-the-workflow-to-use-them).

## Try it

```bash
python start.py https://prokube.ai
kubectl logs deployment/summarize-page
```

The log shows the summary and the command that approves it:

```bash
python approve.py <workflow ID> <proposal>
```

## Change the workflow

Runs that are still waiting continue with the new code, so it must fit what
they have already done. Check that before you deploy:

```bash
python check.py
```

If a run would get stuck, for example because of a new step before the
approval, use the step only in new runs:

```python
if workflow.patched("announce"):
    await workflow.execute_activity(notify, f"Reading {url}", ...)
```

Then run `kubectl apply -k .` again. [`test_workflows.py`](./test_workflows.py)
tests the process without a cluster and skips the 14 days:

```bash
pip install pytest
pytest
```

## Clean up

```bash
kubectl delete -k .
```

Then delete `web-researcher` and `markdown-notes-example` as described in their
examples.
