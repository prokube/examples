# An agent proposes, a person approves

This example lets an agent summarize a web page. A person reads the summary, and
only if they approve it, the workflow saves it with an MCP tool. The agent itself has
no tool for saving.

## Prerequisites

- `kubectl` access to your workspace, see
  [Run the examples](../README.md#run-the-examples).
- The agent `web-researcher` from
  [`kagent/05-agent-with-mcp`](../../kagent/05-agent-with-mcp/), deployed.
- The MCP server `markdown-notes-example` from
  [`mcp-servers/build-custom-mcp-server`](../../mcp-servers/build-custom-mcp-server/),
  deployed.

## How it works

[`activities.py`](./activities.py) has one step for each:

- `ask_agent` sends the question over [A2A](https://a2a-protocol.org/) and
  waits for the answer. A retry sends the same message ID, so the agent does
  not start twice.
- `save_note` calls the tool `save_note`, which replaces a note of the same
  name. A retry does not create a second one.

Both use Agent Gateway's internal address, which needs no API key inside the
workspace and refuses calls from other workspaces.

[`workflows.py`](./workflows.py) calls the first, waits up to 14 days for a
decision, and then calls the second or ends. The decision is a signal, and the first
one counts. While the agent or the tool is down, the run tries again for up to a day.
If the agent itself fails or asks a question back, the run fails with that message.

The person sees exactly the text that is saved. If your process does more than that,
show them facts that the workflow has looked up itself, too, not only what the agent
says. Not every step needs a person: the workflow can also check the answer and ask
only in some cases, for example above an amount.

If something must never happen without a person, don't use an MCP server for it, since
other agents of the workspace may use it, too. Call the system directly in an activity,
with a password from a Secret that only the worker gets.

## Deploy

```bash
kubectl apply -k .
kubectl rollout status deployment/summarize-page
```

[`01-first-workflow`](../01-first-workflow/#deploy) explains the files. To
develop, you can use [a Lab as the worker](../01-first-workflow/#run-it-in-your-lab)
here, too.

## Try it

```bash
kubectl exec deployment/summarize-page -- uv run start.py https://prokube.ai
```

The run asks the agent and then waits for you. Read the summary and decide, with the
ID that `start.py` has printed:

```bash
kubectl exec -it deployment/summarize-page -- uv run approve.py summarize-1a2b3c4d
```

```text
Save this summary? [y/n] y
saved the summary of https://prokube.ai
```

The summary is now the note `https-prokube.ai`. The [Workflows page](/pkui/workflows)
shows the agent's answer, the decision and the call of the tool. The worker may log
`Session termination failed: 202`, which is harmless.

### Approve with your own name

`approve.py` signs in as the pod it runs in, so the run records the pod as the one who
decided. To be recorded yourself, use one of these:

- **Temporal's UI:** open the run on the Workflows page and follow **Open in Temporal**.
  The result of `ask_agent` is the summary. Choose **More Actions > Send a Signal**, the
  name `approve` and as data `true` or `false`.
- **Your computer:** run `approve.py` there, see
  [Run them on your computer](../README.md#run-them-on-your-computer).

Every editor of the workspace can decide this way.

## Clean up

```bash
kubectl delete deployment,serviceaccount,configmap -l app=summarize-page
```

Then delete `web-researcher` and `markdown-notes-example` as described in their
examples.
