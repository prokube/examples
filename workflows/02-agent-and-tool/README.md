# Use an agent and a tool

This example lets an agent summarize a web page and saves the summary with an
MCP tool. The agent only writes the text. What happens with it is decided by
the workflow, so it is the same in every run.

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

[`workflows.py`](./workflows.py) calls them one after the other. While the agent
or the tool is down, the run waits and tries again, for up to a day. If the agent
itself fails or asks a question back, the run fails with that message.

An agent can also give a wrong answer. If your process depends on it, check it in
the workflow, for example that it is JSON with the fields you need. To ask again,
call `ask_agent` again in the workflow. A retry of the same step would only get the
same answer.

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

`start.py` asks Temporal for a new run with the Temporal SDK and waits for its
result. The summary is printed and saved as the note `https-prokube.ai`. The
[Workflows page](/pkui/workflows) shows the agent's answer and the call of the
tool. The worker may log `Session termination failed: 202`, which is harmless.

## Clean up

```bash
kubectl delete deployment,serviceaccount,configmap -l app=summarize-page
```

Then delete `web-researcher` and `markdown-notes-example` as described in their
examples.
