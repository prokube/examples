# Money transfer

This example moves money between two accounts, and pays it back if the deposit fails. It
is Temporal's own
[money transfer project](https://github.com/temporalio/money-transfer-project-template-python),
and their [tutorial](https://learn.temporal.io/getting_started/python/first_program_in_python/)
explains the code. We added only [`client_provider.py`](./client_provider.py), which signs
in to Temporal without a password.

| Part | Here | Normally |
|---|---|---|
| Worker, [`run_worker.py`](./run_worker.py): runs the steps | In your Lab, then as a Deployment | A Deployment |
| Starter, [`run_workflow.py`](./run_workflow.py): asks for a transfer | A script you run | Your own app, such as an online shop |
| Bank, [`banking_service.py`](./banking_service.py) | A list in the worker's memory | The API of a bank |

Worker and starter talk only to the Temporal server, which prokube runs for you. It records
every finished step, so a transfer continues after a crash.

## Run it in your Lab

[Prepare your Lab](../README.md#prepare-your-lab) once. Then start the worker in this
folder. It prints nothing while it waits for work:

```bash
python run_worker.py
```

Start a transfer in a second terminal:

```bash
python run_workflow.py
```

## Repair a transfer while it runs

Break the deposit:

```bash
sed -i 's/self.bank.deposit, data.target/self.bank.deposit_that_fails, data.target/' activities.py
```

Restart the worker and start another transfer. On the [Workflows page](/pkui/workflows),
`withdraw` is done, and Temporal keeps trying `deposit`. Repair the code and restart the
worker again:

```bash
git checkout activities.py
```

The transfer finishes, and the money is withdrawn only once.

## Deploy

Stop the worker in your Lab first, because both would share the work.

```bash
kubectl apply -k .
kubectl rollout status deployment/money-transfer
kubectl exec deployment/money-transfer -- uv run --with temporalio==1.38.0 run_workflow.py
```

This creates a Deployment with the worker, a ConfigMap with the code, and a ServiceAccount
with which the worker signs in. There is no Service, because nobody calls the worker: it
asks Temporal for work.

Normally, the code is in an image. Build it with the [`Dockerfile`](./Dockerfile) and
deploy it with **Create worker** on the [Workflows page](/pkui/workflows).

## Clean up

```bash
kubectl delete deployment,serviceaccount,configmap -l app=money-transfer
```

The Python files except `client_provider.py` are from Temporal, under the
[MIT license](./LICENSE).
