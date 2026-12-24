# Your first workflow

This example checks a stock, waits and places an order. It keeps going when a
step fails and when you stop the program that runs it.

## Prerequisites

A Lab with access to Temporal and the libraries, see
[Run the examples](../README.md#run-the-examples).

## How it works

[`workflows.py`](./workflows.py) is the process:

```python
stock = await workflow.execute_activity(check_stock, item, ...)
await asyncio.sleep(30)  # can be weeks, no program has to run meanwhile
return await workflow.execute_activity(place_order, Order(item, 10 - stock), ...)
```

[`activities.py`](./activities.py) holds the two steps. `place_order` fails on
its first attempt on purpose. Temporal tries again, with longer pauses each time,
until it works or reaches a limit you set.

[`worker.py`](./worker.py) runs both. It can run in your Lab or as a Deployment.

## Your Lab as the worker

This is good for developing: you see the output and restart the worker after a
change. Start it in one terminal:

```bash
python worker.py
```

Start a run in a second one:

```bash
python start.py screws
```

[`start.py`](./start.py) uses the Temporal SDK to ask Temporal for a new run and
waits for its result. The worker does the work. Your own app can start runs in
the same way.

While the run waits, stop the worker with Ctrl+C and start it again. The run still
finishes after about 30 seconds, and the stock is not checked twice:

```text
started reorder-screws
ordered 7 x screws
```

The worker prints the failed first attempt of `place_order` as an error. Open
the run in the [Temporal UI](../README.md#run-the-examples) to see it there,
too.

If `start.py` doesn't return, look at the worker's output. Fix the code and
restart the worker, and the run continues. If the worker prints nothing, check
that `start.py` and `worker.py` use the same task queue.

## A Deployment as the worker

The worker in your Lab stops with the Lab, and runs wait until it is back. A
Deployment keeps running without your Lab, so use one for everything that
others depend on.

Stop the worker in your Lab first. Workers with the same task queue share the
work, so one run could get old code from one and new code from the other.

```bash
kubectl apply -k .
kubectl rollout status deployment/reorder
python start.py nails
kubectl logs deployment/reorder
```

- [`worker.yaml`](./worker.yaml) runs the worker in a public Python image, which
  installs the packages listed in [`worker.py`](./worker.py) when it starts. For
  a workflow you depend on, build an image with the packages instead.
- The label `access-temporal: "true"` lets the pod sign in to Temporal. Your Lab
  has it from **Run workflows on Temporal**.
- [`kustomization.yaml`](./kustomization.yaml) puts the Python files into a
  ConfigMap.

The three examples have a Deployment each, so that you can try them one by one.
They could also share one: a worker can run many workflows if they are written in
the same language, work with the same packages and may have the same access. One
`worker.py` then lists them all:

```python
workflows=[Reorder, SummarizePage, OrderItem],
activities=[check_stock, place_order, ask_agent, save_note, send_order, add_to_stock],
```

Each step needs a name of its own, and every `start.py` uses the task queue of
this worker.

## Change the code

Run `kubectl apply -k .` again. It creates a new ConfigMap, and the Deployment
starts a new pod with it. Open runs are not lost: a run that waits continues
with the new code, and a step that was running starts again.

With GitOps, commit the change instead, and Argo CD applies this folder. Editors of the
workspace can still run other code. If only reviewed code may run, use a separate
workspace in which people are viewers.

The ConfigMap can't be edited in place, because a running worker breaks when
its files change. If you add, remove or reorder steps, read
[Change the workflow](../03-wait-for-delivery/README.md#change-the-workflow) first.

## Clean up

Stop the worker in your Lab with Ctrl+C and delete the Deployment:

```bash
kubectl delete deployment,serviceaccount,configmap -l app=reorder
```
