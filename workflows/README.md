# Workflow examples

A workflow is a process in code that may take minutes or weeks. It repeats steps that
fail, waits for people and other systems, and continues after a crash. The examples run on
[Temporal](https://docs.temporal.io/) and call agents in kagent.

| Example | What it shows |
|---|---|
| [`01-money-transfer`](./01-money-transfer/) | The basics: steps, retries, and repairing a process while it runs |
| [`02-collect-quotes`](./02-collect-quotes/) | A process over weeks with two agents, reminders and the decision of a person |
| [`03-quotes-from-outside`](./03-quotes-from-outside/) | How systems outside the cluster start this process and send it messages |

[`workflows.ipynb`](./workflows.ipynb) runs 01 and 02 from a Lab. Concepts, access and
running a worker on your own computer are in the
[docs](https://prokube.ai/docs/development/agentops/workflows.html).

## Run the examples

Run the commands from the example's folder, in a Lab or on any computer with `kubectl`
access to your workspace. Outside a Lab, write `kubectl -n <workspace>`.

Your runs are on the [Workflows page](/pkui/workflows).

### Prepare your Lab

Only 01 and the notebook run a worker in the Lab. It needs **Run workflows on Temporal**
under **Configurations**, which new Labs have by default, and the library:

```bash
pip install temporalio==1.38.0
```

## Write your own

Copy the closest example and change these files:

- `workflows.py`: the order of the steps, and what to wait for.
- `activities.py`: the steps. Temporal repeats a step that fails, so running it twice must
  do no harm.
- `worker.py` and `worker.yaml`: the program that runs both, and its Deployment. Replace
  the example's name everywhere, also as the task queue in the scripts.

Keep `connect.py`, which signs in.
