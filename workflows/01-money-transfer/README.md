# Your first workflow: a money transfer

This example moves money between two accounts: withdraw it, deposit it, and pay it
back if the deposit fails. A transfer that has started is finished, even if a step
fails or the program that runs it stops halfway.

The code is Temporal's own
[money transfer project](https://github.com/temporalio/money-transfer-project-template-python).
Their [tutorial](https://learn.temporal.io/getting_started/python/first_program_in_python/)
explains it line by line. Here you run it on prokube, first in your Lab and then as a
Deployment. Without a Lab, start with [Deploy](#deploy).

## The parts

| Part | What it does | Where it runs |
|---|---|---|
| Temporal | Keeps a record of every transfer and its finished steps, and hands out the next step. It never runs your code | It is part of prokube, you deploy nothing |
| Worker, [`run_worker.py`](./run_worker.py) | Asks Temporal for work and runs the code of the steps | In a terminal of your Lab, later as the Deployment `money-transfer` |
| Starter, [`run_workflow.py`](./run_workflow.py) | Asks Temporal for one transfer and waits for the result. **Normally**, this is your own app, such as an online shop | In a second terminal, later in the worker's pod |
| Bank, [`banking_service.py`](./banking_service.py) | A list of accounts in the memory of the worker. It checks a payment and returns a transaction ID, but no balance changes. **Normally**, this is the API of a real bank | Inside the worker |

The worker and the starter never talk to each other, only to Temporal. That is why one
of them can be gone while the other goes on.

## How it works

[`workflows.py`](./workflows.py) is the process. It says which step comes when:

1. `withdraw` takes the money from the first account.
2. `deposit` puts it into the second one.
3. If the deposit can't work, `refund` puts it back into the first one.

[`activities.py`](./activities.py) has the code of these three steps. If one fails,
Temporal tries it again. Some errors never go away, such as an unknown account. If
`deposit` ends with one of them, the refund follows right away. If `withdraw` does, the
transfer ends, because there is nothing to pay back.

We have changed one file: [`client_provider.py`](./client_provider.py) signs in to
Temporal, with the identity of your Lab or pod. You need no password or API key.

## Run it in your Lab

[Prepare your Lab](../README.md#prepare-your-lab) once. Then start the worker in a
terminal, in this folder. It prints nothing while it waits for work:

```bash
python run_worker.py
```

Start a transfer in a second terminal:

```bash
python run_workflow.py
```

```text
Result: Transfer complete (transaction IDs: W-7da30a38-…, D-5e749c21-…)
```

### Repair a transfer while it runs

Now break the deposit. This makes `activities.py` call a function that always fails:

```bash
sed -i 's/self.bank.deposit, data.target/self.bank.deposit_that_fails, data.target/' activities.py
```

Stop the worker with Ctrl+C, start it again, and start another transfer. The worker
shows an error every few seconds, and `run_workflow.py` waits. On the
[Workflows page](/pkui/workflows), open the `pay-invoice-701` that is still running:
`withdraw` is done, and Temporal keeps trying `deposit`.

Repair the code, and stop and start the worker once more:

```bash
git checkout activities.py
```

The transfer finishes. Temporal has kept what was done, so the money is withdrawn only
once.

## Deploy

The worker in your Lab stops with the Lab, and transfers wait until it is back. If
others depend on it, run it as a Deployment. Stop the worker in your Lab first:
workers with the same task queue share the work, so one transfer could get old code
from one and new code from the other.

```bash
kubectl apply -k .
kubectl rollout status deployment/money-transfer
```

This creates three resources:

| Resource | What it is for |
|---|---|
| Deployment `money-transfer` | One pod with the worker. There is no Service or URL, because nobody calls the worker: it asks Temporal for work |
| ConfigMap `money-transfer-…` | The Python files, mounted into the pod. **Normally**, they are in an image, see [Build an image](#build-an-image) |
| ServiceAccount `money-transfer` | The identity with which the worker signs in to Temporal |

In [`worker.yaml`](./worker.yaml), the label `access-temporal: "true"` is the part that
is specific to prokube. It gives the pod a token for Temporal and sets the `TEMPORAL_*`
variables that `client_provider.py` reads. The pod uses a public Python image, which
installs Temporal's library when it starts.

Start a transfer in the worker's pod. This works from any computer with `kubectl`:

```bash
kubectl exec deployment/money-transfer -- uv run --with temporalio==1.38.0 run_workflow.py
```

If it doesn't finish, look at the worker's log. Fix the code and deploy it again, and
the transfer continues:

```bash
kubectl logs deployment/money-transfer
```

### See the refund

Start a transfer to an account that doesn't exist. Select **Start run** on the
[Workflows page](/pkui/workflows), with the workflow type `MoneyTransfer`, the task
queue `TRANSFER_MONEY_TASK_QUEUE` and this input:

```json
{"source_account": "85-150", "target_account": "00-000", "amount": 250, "reference_id": "12346"}
```

The run ends as **Failed**, because the transfer didn't work. Its timeline shows that
`refund` ran after `deposit` had failed.

## Build an image

The examples use a ConfigMap, so that there is nothing to build. Normally, the
code and its packages are in an image, as in
[Temporal's guide](https://docs.temporal.io/production-deployment/worker-deployments/deploy-workers-to-aws-eks).
Then a worker starts without downloading anything, and you can scan the image and
go back to an older one.

Build it with the [`Dockerfile`](./Dockerfile), with a new tag for each change. In
a Lab, add `--builder pk-builder`:

```bash
docker buildx build --platform linux/amd64 --push -t <registry>/money-transfer:1 .
```

Deploy it with **Create worker** on the [Workflows page](/pkui/workflows). Or set
it as the `image` in `worker.yaml`, and remove `command`, `workingDir`, `env`,
`volumeMounts` and `volumes` there, and the ConfigMap in `kustomization.yaml`.

In its pod, start the scripts with `python` instead of `uv run`.

## Change the code

Run both commands from [Deploy](#deploy) again. The first creates a new ConfigMap,
and the Deployment starts a new pod with it. The second waits until the new pod has
replaced the old one. A new image tag does the same. Open runs are not lost: they
continue with the new code, and a step that was running starts again.

If you add, remove or reorder steps, open runs may not fit the new code. Temporal's
guide to [versioning](https://docs.temporal.io/develop/python/workflows/versioning)
shows what to do, and their
[replay sample](https://github.com/temporalio/samples-python/tree/main/replay) how to
check it before you deploy.

With GitOps, commit the change instead, and Argo CD applies this folder. If only
reviewed code may run, use a separate workspace in which people are viewers:
editors could still deploy other code with `kubectl`.

## Clean up

```bash
kubectl delete deployment,serviceaccount,configmap -l app=money-transfer
```

The Python files except `client_provider.py` are from Temporal, under the
[MIT license](./LICENSE).
