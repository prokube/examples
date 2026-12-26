# Workflow examples

A workflow is a process written in code that may take minutes or weeks. It calls
agents and tools, repeats steps that fail, waits for people and other systems, and
continues after a crash. The examples run on [Temporal](https://docs.temporal.io/).

They are in Python. Temporal has
[SDKs for other languages](https://docs.temporal.io/develop), too, such as Go,
Java and TypeScript.

For a short process with fixed steps, an agent with your own code can be enough, as in
[`10-own-image`](../kagent/10-own-image/). For batch jobs on data, use
[pipelines](../pipelines/).

| Example | What it shows |
|---|---|
| [`01-first-workflow`](./01-first-workflow/) | Steps, retries and waiting, in a Lab and as a Deployment |
| [`02-agent-and-tool`](./02-agent-and-tool/) | An agent proposes, a person approves, the workflow acts with an MCP tool |
| [`03-wait-for-delivery`](./03-wait-for-delivery/) | Waiting for something outside, changing the code while runs wait, tests |
| [`04-events-from-outside`](./04-events-from-outside/) | Starting runs and sending them events from outside the cluster |

Example 02 also needs an agent and a tool from [`kagent`](../kagent/) and
[`mcp-servers`](../mcp-servers/), and 04 uses the workflow of 03.

## Run the examples

Start with 01 in your prokube Lab, where you can watch the worker and change its
code quickly. The others run in pods of their own, and so can 01.

A Lab is not required. From any computer with `kubectl` access to your workspace, you
can deploy the examples and run their scripts in the worker's pod. You can also run them
[on your computer](#run-them-on-your-computer) itself.

Run the commands from the example's folder. Outside a Lab, write
`kubectl -n <workspace>` instead of `kubectl`.

Your runs are on the [Workflows page](/pkui/workflows), at
`https://<your-prokube-domain>/pkui/workflows`, with every step, its input and
its result. You can also start and end runs there. **Open in Temporal** leads to
Temporal's own UI, which shows every recorded event.

### Prepare your Lab

Your Lab needs access to Temporal: **Run workflows on Temporal** under
**Configurations**. New Labs have it, unless you switch it off under **Advanced
Options**. For an older Lab, select it with **Edit**. Without it, the worker stops
with `KeyError: 'TEMPORAL_ADDRESS'`.

Install the libraries once:

```bash
pip install temporalio==1.38.0 mcp==1.30.0
```

[`workflows.ipynb`](./workflows.ipynb) runs 01, 02 and 03 from a Lab.

### Run them on your computer

With your own editor and debugger, you try a change without building or deploying
anything. The runs are in your workspace, and you see them on the Workflows page.

Install [uv](https://docs.astral.sh/uv/) and `pk`, the command line of the
[prokube SDK](https://github.com/prokube/prokube-sdk), sign in, and tell the scripts
where Temporal is:

```bash
uv tool install 'prokube-sdk[cli] @ git+https://github.com/prokube/prokube-sdk@v1.1.0'
pk auth login https://<your-prokube-domain> --workspace <workspace>
export TEMPORAL_ADDRESS=<your-prokube-domain>:443
export TEMPORAL_NAMESPACE=<workspace>
```

Then run the scripts with uv, which installs their libraries:

```bash
cd 01-first-workflow
uv run worker.py
```

You have the same rights as in the prokube UI: editors can run workers and start runs.

- **Use a task queue of your own**, for example `reorder-anna` in `worker.py` and
  `start.py`. With the same name as a worker in the cluster, both share the work, and
  some steps of real runs end up on your computer.
- **To stop at breakpoints**, set `TEMPORAL_DEBUG=1`. Otherwise Temporal treats a
  workflow that stands still for two seconds as broken.
- **Agents and tools stay in the cluster.** You can start and approve runs of 02 from
  your computer, but its worker has to run in the cluster or in a Lab.

Without prokube, you can develop with
[Temporal's own server](https://docs.temporal.io/develop/python/set-up-your-local-python)
on your computer, or with tests that need no server, as in
[03](./03-wait-for-delivery/README.md#change-the-workflow).

## How workflows are built

- **[Workflow](https://docs.temporal.io/workflows)** (`workflows.py`): the order of
  the steps and what to wait for. Temporal repeats this code to restore a run, so it
  must [decide the same way every time](https://docs.temporal.io/workflow-definition#deterministic-constraints).
  It must not call other systems itself, or use random numbers or the current time
  (`workflow.now()` gives the time).
- **[Activity](https://docs.temporal.io/activities)** (`activities.py`): one step. Any
  code. Temporal repeats it if it fails, so running it twice must do no harm.
- **[Worker](https://docs.temporal.io/workers)** (`worker.py`): the program that runs
  both, in a Lab or as a Deployment. One worker can run several workflows if they are
  written in the same language. Nothing is lost while no worker runs.
- **[Task queue](https://docs.temporal.io/task-queue)**: holds the work until a worker
  takes it. Its name connects a started run with its worker.
- **[Signal](https://docs.temporal.io/sending-messages)**: a message to a run that
  waits, such as the approval in 02 or the delivery in 03.
- **Identity** (`connect.py`): a worker signs in as the ServiceAccount of its
  pod, and on your computer as you. There is no password or API key.

## Write your own

Copy the example that is closest to your process and add what you need from the
others: most processes start with an event in another system, as in 04, call
something, as in 02, and wait for something, as in 03.
Replace the name, such as `order-item`, everywhere in the folder: it names the task
queue, the Deployment and its label, the ServiceAccount and the ConfigMap. If you use
a receiver as in 04, change the names there, too: with a wrong task queue it starts
runs that no worker picks up.

Temporal's [Python guide](https://docs.temporal.io/develop/python) covers the
rest, for example schedules and steps that run at the same time.

In another language, only the sign-in is specific to prokube: read the token
from the file `TEMPORAL_TOKEN_FILE` and pass it as the API key, as in
[`connect.py`](./01-first-workflow/connect.py). Read it again every minute,
because it expires.

## Before others depend on it

- **Build an image** with your code and its packages, see
  [Build an image](./01-first-workflow/README.md#build-an-image). The ConfigMaps
  only keep the examples short.
- **Limit the retries.** Set `schedule_to_close_timeout`, as 02 does. Without it, a
  step that can't work, for example because of a wrong address, is tried forever.
- **Limit the load.** A worker runs up to 100 steps at the same time. If a model or
  another system can't take that many, set `max_concurrent_activities` in `worker.py`.
  The other steps wait in the task queue.
- **Tell somebody about failures.** Nobody gets a message when a run fails. Catch
  `ActivityError` in the workflow and call a step that opens a ticket or sends a
  message. The [Workflows page](/pkui/workflows) lists failed runs. A bug in the
  workflow's own code doesn't end a run: it is shown as **Stuck** and goes on once you
  deploy a fix.
- **Write only once.** Send a key with every write, so that the other system ignores a
  repeated one. `send_order` in 03 shows how to build it. If runs may be started again
  by hand, use your own ID, such as the order number, instead of the run ID.
- **Keep secrets out of inputs and results.** Temporal stores them, and everyone in
  the workspace can read them. Steps read passwords from a Kubernetes Secret.
  Think about personal data, too.
- **Test before you deploy**, see
  [Change the workflow](./03-wait-for-delivery/README.md#change-the-workflow).
