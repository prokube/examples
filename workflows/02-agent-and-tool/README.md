# Use an agent and a tool

This example lets an agent summarize a web page and saves the summary with an
MCP tool. The agent only writes the text. What happens with it is decided by
the workflow, so it is the same in every run.

## Prerequisites

- A Lab with access to Temporal and the libraries, see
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
or the tool is down, the run waits and tries again. If the agent itself fails or
asks a question back, the run fails with that message.

## Your Lab as the worker

```bash
python worker.py
```

In a second terminal:

```bash
python start.py https://prokube.ai
```

`start.py` asks Temporal for a new run with the Temporal SDK and waits for its
result. The summary is printed and saved as the note `https-prokube.ai`.
The worker may log `Session termination failed: 202`, which is harmless.

## A Deployment as the worker

Instead of your Lab, a Deployment can be the worker, as in
[`01-first-workflow`](../01-first-workflow/#a-deployment-as-the-worker). Stop the
worker in your Lab first:

```bash
kubectl apply -k .
kubectl rollout status deployment/summarize-page
python start.py https://prokube.ai
```

## Clean up

Stop the worker in your Lab with Ctrl+C and delete the Deployment:

```bash
kubectl delete deployment,serviceaccount,configmap -l app=summarize-page
```

Then delete `web-researcher` and `markdown-notes-example` as described in their
examples.
