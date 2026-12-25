# Your first workflow

This example checks a stock, waits and places an order. It keeps going when a
step fails and when the program that runs it stops.

You run it in your Lab first, where you can watch the worker and change its code
quickly, and then as a Deployment. Without a Lab, start with [Deploy](#deploy).

## How it works

[`workflows.py`](./workflows.py) is the process:

```python
stock = await workflow.execute_activity(check_stock, item, ...)
await asyncio.sleep(30)  # can be weeks, no program has to run meanwhile
return await workflow.execute_activity(place_order, Order(item, 10 - stock), ...)
```

[`activities.py`](./activities.py) holds the two steps. `place_order` fails on
its first attempt on purpose. Temporal tries again, with longer pauses each time,
until it works. [`02-agent-and-tool`](../02-agent-and-tool/) sets a limit.

[`worker.py`](./worker.py) runs both.

## Run it in your Lab

[Prepare your Lab](../README.md#prepare-your-lab) once. Then start the worker in a
terminal, in this folder:

```bash
python worker.py
```

Start a run in a second terminal:

```bash
python start.py screws
```

[`start.py`](./start.py) uses the Temporal SDK to ask Temporal for a new run and
waits for its result. The worker does the work. Your own app can start runs in
the same way. After about 30 seconds:

```text
started reorder-screws
ordered 7 x screws
```

The worker's terminal shows a long error, too. That is the first attempt of
`place_order`, which fails on purpose.

Now stop the worker while a run waits. Start another run:

```bash
python start.py nails
```

When the worker prints `checking the stock of nails`, stop it with Ctrl+C and start
it again. The run continues where it was: `start.py` prints `ordered 7 x nails`, and
the stock is not checked twice.

The [Workflows page](/pkui/workflows) shows both runs with every step. After a
change to the code, restart the worker in the same way.

## Deploy

The worker in your Lab stops with the Lab, and runs wait until it is back. If others
depend on it, run it as a Deployment.

Stop the worker in your Lab first. Workers with the same task queue share the work,
so one run could get old code from one and new code from the other.

```bash
kubectl apply -k .
kubectl rollout status deployment/reorder
```

- [`worker.yaml`](./worker.yaml) runs the worker in a public Python image, which
  installs the packages listed in [`worker.py`](./worker.py) when it starts.
- The label `access-temporal: "true"` lets the pod sign in to Temporal, and sets
  the `TEMPORAL_*` variables that [`connect.py`](./connect.py) reads.
- [`kustomization.yaml`](./kustomization.yaml) puts the Python files into a
  ConfigMap. Normally you would [build an image](#build-an-image).

Start a run in the worker's pod. This works from any computer with `kubectl`:

```bash
kubectl exec deployment/reorder -- uv run start.py bolts
```

Or select **Start run** on the [Workflows page](/pkui/workflows), with the
workflow type `Reorder`, the task queue `reorder` and the input `"bolts"`.

To see that the run survives here, too, delete the pod from a second terminal while
the run waits:

```bash
kubectl delete pod -l app=reorder
```

`start.py` stops with the pod, but the run goes on: Kubernetes starts a new pod, which
finishes it. Open `reorder-bolts` on the [Workflows page](/pkui/workflows) to see
the result, and the error of the first `place_order`. **Open in Temporal** shows the
run in Temporal's own UI.

If a run doesn't finish, look at the worker's log. Fix the code and deploy it
again, and the run continues. If the log shows nothing, check that `start.py` and
`worker.py` use the same task queue.

```bash
kubectl logs deployment/reorder
```

## Build an image

The examples use a ConfigMap, so that there is nothing to build. Normally, the
code and its packages are in an image, as in
[Temporal's guide](https://docs.temporal.io/production-deployment/worker-deployments/deploy-workers-to-aws-eks).
Then a worker starts without downloading anything, and you can scan the image and
go back to an older one.

Build it with the [`Dockerfile`](./Dockerfile), with a new tag for each change. In
a Lab, add `--builder pk-builder`:

```bash
docker buildx build --platform linux/amd64 --push -t <registry>/reorder:1 .
```

Deploy it with **Create worker** on the [Workflows page](/pkui/workflows). Or set
it as the `image` in `worker.yaml`, and remove `command`, `workingDir`, `env`,
`volumeMounts` and `volumes` there, and the ConfigMap in `kustomization.yaml`.

In its pod, start the scripts with `python` instead of `uv run`.

## One worker for several workflows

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

Run both commands from [Deploy](#deploy) again. The first creates a new ConfigMap,
and the Deployment starts a new pod with it. The second waits until the new pod has
replaced the old one. A new image tag does the same. Open runs are not lost: a run
that waits continues with the new code, and a step that was running starts again.

With GitOps, commit the change instead, and Argo CD applies this folder. If only
reviewed code may run, use a separate workspace in which people are viewers:
editors could still deploy other code with `kubectl`.

The ConfigMap can't be edited in place, because a running worker breaks when
its files change. If you add, remove or reorder steps, read
[Change the workflow](../03-wait-for-delivery/README.md#change-the-workflow) first.

## Clean up

```bash
kubectl delete deployment,serviceaccount,configmap -l app=reorder
```
