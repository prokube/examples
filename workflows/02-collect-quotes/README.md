# Collect quotes: agents, suppliers and a person in one process

A company needs 500 housings. This example asks three suppliers for a quote, reminds
those who don't answer, lets agents read and compare the quotes, and orders once a
person has decided. In real life, this takes weeks.

An agent alone can't do this. It works while somebody talks to it, and it can't wake
up in three days to send a reminder. Here, the workflow runs the process and calls an
agent whenever something has to be read or judged. The agents run in kagent, like all
agents on prokube.

## The parts

You deploy two agents and one worker:

| Resource | What it is for |
|---|---|
| AgentTemplate and Agent `quote-reader` | Reads one quote and names price, delivery time and conditions. The template has the instructions and the model, and the Agent runs it in kagent |
| AgentTemplate and Agent `quote-advisor` | Compares all quotes and recommends a supplier |
| Deployment `collect-quotes` | The worker: one pod that runs the process. It asks Temporal for work and calls the agents |
| ConfigMap `collect-quotes-…` | The Python files for this pod |
| ServiceAccount `collect-quotes` | The identity with which the worker signs in to Temporal |

Temporal itself is part of prokube. You deploy nothing for it.

A real process also needs suppliers, a mail server and an ERP system. We have none
here, so something simple stands in for each of them:

| Here | In real life |
|---|---|
| A line in the worker's log | An e-mail to a supplier |
| [`send_quote.py`](./send_quote.py), which you run | The supplier's answer, from a mailbox or a supplier portal. [`03-quotes-from-outside`](../03-quotes-from-outside/) builds the way in |
| [`choose.py`](./choose.py), which you run | A form, a chat or a ticket in which a colleague decides |
| Another line in the worker's log | The order in your ERP system |
| 1 minute until the reminder, 3 minutes until the end | 3 days and 14 days |

Only these stand-ins have to change for a real process, most of them in
[`activities.py`](./activities.py). The order of the steps stays the same.

## How it works

[`workflows.py`](./workflows.py) is the process:

```mermaid
flowchart LR
  S([start]) --> A1[ask alpha] --> W1{{wait, remind, wait}} --> R1[quote-reader]
  S --> A2[ask beta] --> W2{{wait, remind, wait}} --> R2[quote-reader]
  S --> A3[ask gamma] --> W3{{wait, remind, wait}} --> R3[quote-reader]
  R1 & R2 & R3 --> C[quote-advisor] --> P{{a person decides}} --> O[place the order]
```

1. **Ask.** All suppliers get their request at the same time.
2. **Wait.** The run waits for each supplier on its own. Who hasn't answered in time
   gets a reminder. Who still doesn't answer is left out.
3. **Read.** As soon as a quote is there, `quote-reader` reads it. The others can still
   be missing.
4. **Compare.** When all quotes are read, `quote-advisor` recommends one.
5. **Decide.** A person sees the quotes and the recommendation, and chooses. The agents
   can't order anything, because only the workflow can. Without a decision, the run ends
   after 14 days and orders nothing.

`get_offer` is steps 1 to 3 for one supplier. The run calls it once for each supplier,
all at the same time.

While a run waits, nothing of it has to be in memory. Temporal has recorded what is
done, and wakes the run up when a quote arrives or the time is over. Quotes and the
decision reach it as [signals](https://docs.temporal.io/sending-messages), which are
messages to one run.

If an agent is down or fails, Temporal asks it again, for up to a day. If an agent asks
something back instead of answering, the run fails, since nobody is there to reply. A
question to an agent goes through Agent Gateway's address inside the cluster, which
needs no API key and refuses calls from other workspaces.

## Deploy

You need `kubectl` access to your workspace, see
[Run the examples](../README.md#run-the-examples), and a model for the agents, see
[Choose a model](../../kagent/01-basic-agent/README.md#choose-a-model).

First the two agents, in [`agents.yaml`](./agents.yaml). Replace `<model-config>` with
the name of your model. They have no tools, and run on the workspace's `default` harness,
which the [basic agent](../../kagent/01-basic-agent/README.md#deploy) uses, too:

```bash
sed 's/MODEL_CONFIG/<model-config>/' agents.yaml | kubectl apply -f -
kubectl wait --for=condition=Ready agent.api.kagent.dev/quote-reader \
  agent.api.kagent.dev/quote-advisor --timeout=5m
```

Then the worker, with a ServiceAccount to sign in to Temporal and a ConfigMap with the
Python files, as in [01](../01-money-transfer/README.md#deploy):

```bash
kubectl apply -k .
kubectl rollout status deployment/collect-quotes
```

## Try it

You play the suppliers and the person who decides. Watch what the worker sends to the
suppliers in a second terminal:

```bash
kubectl logs -f deployment/collect-quotes
```

Start a run. It prints an ID, which the next commands need:

```bash
kubectl exec deployment/collect-quotes -- uv run start.py "500 aluminium housings"
```

Answer as the supplier alpha within the first minute:

```bash
kubectl exec deployment/collect-quotes -- uv run send_quote.py quotes-1a2b3c4d alpha
```

Beta and gamma get a reminder after a minute. Then answer as beta, within three minutes
of the start. Gamma never answers.

```bash
kubectl exec deployment/collect-quotes -- uv run send_quote.py quotes-1a2b3c4d beta
```

While the run waits for gamma, delete the worker:

```bash
kubectl delete pod -l app=collect-quotes
```

Kubernetes starts a new one, and the run goes on where it was. No supplier is asked
twice. The log command ends with the old pod, so start it again. After three minutes, the
run goes on without gamma.

Look at the quotes and decide:

```bash
kubectl exec -it deployment/collect-quotes -- uv run choose.py quotes-1a2b3c4d
```

```text
--- alpha
Thank you for your request. We can make the 500 housings for EUR 11.80 each. …

In short: Total EUR 6,800, delivery three weeks after order. Not stated: shipping, VAT …

--- beta
Hello, our price for all 500 is EUR 6,450, freight included. …

In short: EUR 6,450 total, freight included, delivery in 9 weeks …

--- Recommendation
Recommendation: beta. It is the lowest stated total, EUR 350 below alpha's …

Order from [alpha/beta/nobody]: alpha
ordered 500 aluminium housings from alpha
```

The agent recommends the cheaper supplier. You can still choose the faster one, as here.

Open the run on the [Workflows page](/pkui/workflows). The timeline shows the
suppliers next to each other, both agents, the reminders and your decision.

### Decide with your own name

`choose.py` signs in as the pod it runs in, so the run records the pod as the one who
decided. To be recorded yourself, use one of these:

- **Temporal's UI:** open the run on the Workflows page and follow **Open in Temporal**.
  The result of the last `ask_agent` is the recommendation. Choose **More Actions > Send
  a Signal**, the name `choose` and as data the supplier in quotes, for example `"alpha"`.
- **Your computer:** run `choose.py` there, see
  [Run them on your computer](../README.md#run-them-on-your-computer).

Every editor of the workspace can decide this way.

## Test it

[`test_workflows.py`](./test_workflows.py) runs the process with fake steps. It needs
no cluster and skips the waiting times, so 14 days take less than a second:

```bash
pip install temporalio==1.38.0 httpx pytest
pytest
```

If a test doesn't end, a step has no fake.

## Make it yours

- **Replace the stand-ins** in `activities.py`: `send_message` and `place_order` can
  call any system. Take passwords from a Kubernetes Secret.
- **Keep the order out of the agents' hands.** If something must never happen without a
  person, don't make it a tool of an MCP server either, since other agents of the
  workspace may use it, too.
- **Show the person the original, not only advice.** `choose.py` prints each quote as the
  supplier wrote it. A quote comes from outside and could try to influence the agents.

## Clean up

Runs that still wait don't end with the worker. Decide them first, or open them on the
[Workflows page](/pkui/workflows) and select **Terminate**. Then delete what you deployed:

```bash
kubectl delete deployment,serviceaccount,configmap -l app=collect-quotes
kubectl delete -f agents.yaml
```
