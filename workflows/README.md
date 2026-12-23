# Workflow examples

A workflow is a process written in Python that may take minutes or weeks: it
runs steps, calls agents and tools, and waits for other systems.
[Temporal](https://docs.temporal.io/) records every finished step, so a run
continues where it was after a crash or a restart.

For batch jobs on data, use [pipelines](../pipelines/) instead.

| Example | What it shows |
|---|---|
| [`01-first-workflow`](./01-first-workflow/) | Steps, retries and waiting, in your Lab and as a Deployment |
| [`02-agent-and-tool`](./02-agent-and-tool/) | A workflow that uses an agent and an MCP tool |
| [`03-wait-for-delivery`](./03-wait-for-delivery/) | Waiting for something outside, changing the code while runs wait, tests |

Example 02 also needs an agent and a tool from [`kagent`](../kagent/) and
[`mcp-servers`](../mcp-servers/).

## Run the examples

You need a prokube Lab. New Labs have access to Temporal: when you create one,
leave **Run workflows on Temporal** under **Advanced Options** switched on. Run
the commands in a Lab terminal, from the example's folder. Install the
libraries once:

```bash
pip install temporalio==1.38.0 mcp==1.30.0
```

Or open [`workflows.ipynb`](./workflows.ipynb), which runs all three.

Your runs are listed at
`https://<your-prokube-domain>/temporal/namespaces/<workspace>/workflows`, with
every step, its input and its result.

## How workflows are built

- **Workflow** (`workflows.py`): the order of the steps and what to wait for.
  Temporal repeats this code to restore a run, so it must not call other
  systems itself, or use random numbers or the current time (`workflow.now()`
  gives the time).
- **Activity** (`activities.py`): one step. Any Python code. Temporal repeats it
  if it fails, so running it twice must do no harm.
- **Worker** (`worker.py`): the program that runs both, in your Lab or as a
  Deployment. One worker can run several workflows if they are written in the
  same language. Nothing is lost while no worker runs.
- **Task queue**: the name that connects a started run with its worker.
- **Identity** (`connect.py`): a worker signs in as the ServiceAccount of its
  pod. There is no password or API key.

## Write your own

Copy the example that is closest to your process. Replace its name, such as
`order-item`, everywhere in the folder: it names the task queue, the Deployment
and its label, the ServiceAccount and the ConfigMap.

Temporal's [Python guide](https://docs.temporal.io/develop/python) covers the
rest, for example schedules and steps that run at the same time.
