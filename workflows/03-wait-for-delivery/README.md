# Wait for a delivery

This example orders something and waits until another program reports the
delivery, which can take days. It also shows how to change a workflow while runs
are waiting, and how to test it.

## Prerequisites

A Lab with access to Temporal and the libraries, see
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

[`deliver.py`](./deliver.py) sends the signal with the Temporal SDK. In practice
this would be a script or service in this workspace. Its pod needs the label
`access-temporal: "true"`.

## Deploy

A run may wait longer than your Lab is running, so this example uses a
[Deployment as the worker](../01-first-workflow/#a-deployment-as-the-worker):

```bash
kubectl apply -k .
kubectl rollout status deployment/order-item
```

## Try it

Order seven screws. `start.py` asks Temporal for a new run with the Temporal SDK
and ends right away, the run goes on without it:

```bash
python start.py screws 7
```

Report that five have arrived:

```bash
python deliver.py screws 5
```

```text
received 5 of 7 x screws
```

## Change the workflow

Add a new step to `worker.py` and to the fake steps in
[`test_workflows.py`](./test_workflows.py), too. The test runs the process without a
cluster and skips the 14 days:

```bash
pip install pytest
pytest
```

If the test doesn't end, a step has no fake.

Runs that are still waiting continue with the new code, so it must fit what
they have already done. Check that before you deploy:

```bash
python check.py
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
end them in the [Temporal UI](../README.md#run-the-examples) with **Terminate**.
