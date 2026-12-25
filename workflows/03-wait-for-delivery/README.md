# Wait for a delivery

This example orders something and waits until another program reports the
delivery, which can take days. It also shows how to change a workflow while runs
are waiting, and how to test it.

## Prerequisites

`kubectl` access to your workspace, see
[Run the examples](../README.md#run-the-examples).

## How it works

A run receives messages from outside as signals. [`workflows.py`](./workflows.py)
stores the delivery and waits for it up to 14 days:

```python
@workflow.signal
def delivery(self, amount: int) -> None:
    self.delivered = amount

await workflow.wait_condition(lambda: self.delivered is not None, timeout=timedelta(days=14))
```

This run expects one delivery and then ends. If there can be several, send an ID with
each, collect them by it and wait until everything is there.

[`deliver.py`](./deliver.py) sends the signal with the Temporal SDK. In practice
this would be a script or service in this workspace. Its pod needs the label
`access-temporal: "true"`. For programs outside the cluster, see
[`04-events-from-outside`](../04-events-from-outside/).

## Deploy

```bash
kubectl apply -k .
kubectl rollout status deployment/order-item
```

[`01-first-workflow`](../01-first-workflow/#deploy) explains the files.

## Try it

Order seven screws. `start.py` asks Temporal for a new run with the Temporal SDK
and ends right away, the run goes on without it:

```bash
kubectl exec deployment/order-item -- uv run start.py screws 7
```

The run is now on the [Workflows page](/pkui/workflows) and waits. Report that
five have arrived:

```bash
kubectl exec deployment/order-item -- uv run deliver.py screws 5
```

```text
received 5 of 7 x screws
```

## Change the workflow

Write a new step in `activities.py`, call it in `workflows.py` and list it in
`worker.py`. Add a fake one to [`test_workflows.py`](./test_workflows.py), too. The
test runs the process without a cluster and skips the 14 days:

```bash
pip install temporalio==1.38.0 pytest
pytest
```

If the test doesn't end, a step has no fake.

Runs that are still waiting continue with the new code, so it must fit what
they have already done. Check that before you deploy: copy the changed files to
the running pod and run [`check.py`](./check.py) there, without touching the
worker.

```bash
pod=$(kubectl get pod -l app=order-item -o jsonpath='{.items[0].metadata.name}')
kubectl cp . "$pod:/tmp/new"
kubectl exec "$pod" -- uv run /tmp/new/check.py
```

With an image, run it in a pod of the new image:

```bash
kubectl run check --rm -i --restart=Never --image=<image> \
  --labels=access-temporal=true -- python check.py
```

If a run would get stuck, for example because of a new step before the wait, use
the step only in new runs:

```python
if workflow.patched("tell-warehouse"):
    await workflow.execute_activity(tell_warehouse, order, ...)
```

Then deploy it as before, with `kubectl apply -k .` or
[through GitOps](../01-first-workflow/README.md#change-the-code).

## Clean up

```bash
kubectl delete deployment,serviceaccount,configmap -l app=order-item
```

This doesn't end runs that are still waiting. Report their delivery first, or
open them on the [Workflows page](/pkui/workflows) and select **Terminate**.
