# Collect quotes

This example asks three suppliers for a quote, reminds those who don't answer, lets two
agents read and compare the quotes, and orders from the supplier a person chooses.

An agent alone can't do this: it can't wait for two weeks or wake up to send a reminder.
The workflow can, and calls the agents when there is something to read.

```mermaid
flowchart LR
  A[ask suppliers] --> W{{wait, remind}} --> R[quote-reader] --> C[quote-advisor] --> P{{person decides}} --> O[order]
```

| Part | Here | Normally |
|---|---|---|
| Process, [`workflows.py`](./workflows.py) | Deployment `collect-quotes`, the worker | The same |
| Agents, [`agents.yaml`](./agents.yaml) | `quote-reader` and `quote-advisor` in kagent | The same |
| E-mails and the order, [`activities.py`](./activities.py) | Lines in the worker's log | Your mail server and ERP system |
| Answers of the suppliers | You run [`send_quote.py`](./send_quote.py) | A mailbox or a portal, see [03](../03-quotes-from-outside/) |
| Decision | You run [`choose.py`](./choose.py) | A form, a chat or a ticket |
| Reminder and deadline | After 1 and 3 minutes | After 3 and 14 days |

## Deploy

The agents need a [model](../../kagent/01-basic-agent/README.md#choose-a-model) and the
`default` harness from [`01-basic-agent`](../../kagent/01-basic-agent/README.md#deploy).

```bash
sed 's/MODEL_CONFIG/<model-config>/' agents.yaml | kubectl apply -f -
kubectl wait --for=condition=Ready agent.api.kagent.dev/quote-reader \
  agent.api.kagent.dev/quote-advisor --timeout=5m
```

Then the worker:

```bash
kubectl apply -k .
kubectl rollout status deployment/collect-quotes
```

## Try it

Start a run. It prints an ID for the next commands:

```bash
kubectl exec deployment/collect-quotes -- uv run start.py "500 aluminium housings"
```

Answer as two of the suppliers, within three minutes. Gamma never answers:

```bash
kubectl exec deployment/collect-quotes -- uv run send_quote.py quotes-1a2b3c4d alpha
kubectl exec deployment/collect-quotes -- uv run send_quote.py quotes-1a2b3c4d beta
```

Delete the worker while the run waits for gamma. The new pod goes on where the old one
stopped, and nobody is asked twice:

```bash
kubectl delete pod -l app=collect-quotes
kubectl rollout status deployment/collect-quotes
```

After three minutes, the run goes on without gamma. See the quotes and what the agents
say, and decide:

```bash
kubectl exec -it deployment/collect-quotes -- uv run choose.py quotes-1a2b3c4d
```

```text
Order from [alpha/beta/nobody]: alpha
ordered 500 aluminium housings from alpha
```

The [Workflows page](/pkui/workflows) shows all steps on a timeline. You can also
[decide in Temporal's UI](https://prokube.ai/docs/development/agentops/workflows.html#let-a-person-approve),
which records your name.

## Test

The tests need no cluster and skip the 14 days:

```bash
pip install temporalio==1.38.0 httpx pytest
pytest
```

## Clean up

First decide or terminate runs that still wait.

```bash
kubectl delete deployment,serviceaccount,configmap -l app=collect-quotes
kubectl delete -f agents.yaml
```
