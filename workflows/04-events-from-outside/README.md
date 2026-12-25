# Events from outside

This example lets programs outside the cluster start runs of
[`03-wait-for-delivery`](../03-wait-for-delivery/) and report deliveries to them. A
small web service in your workspace receives the events and passes them on to
Temporal.

## Prerequisites

- `kubectl` access to your workspace, see
  [Run the examples](../README.md#run-the-examples).
- The worker of example 03: `kubectl apply -k ../03-wait-for-delivery`

## How it works

[`receiver.py`](./receiver.py) has one path for each kind of event:

| Event | What the receiver does |
|---|---|
| `POST /orders` | Starts a run with the workflow ID `order-<number>` |
| `POST /orders/<number>/delivery` | Sends the signal `delivery` to this run |

Three things matter in every receiver:

- **Find the right run.** The order number is part of the workflow ID, so later events
  find the run.
- **Expect the same event twice.** Senders repeat an event if they get no answer.
  With `REJECT_DUPLICATE`, Temporal refuses a second run with the same ID until it
  deletes the first one, by default 30 days after its end. Signals have no such check.
  The workflow of 03 expects one delivery and then ends. If there can be several, send
  an ID with each and collect them by it.
- **Tell the sender whether to try again.** Many senders decide it by the status code:

  | Code | Meaning | Try again? |
  |---|---|---|
  | `200` | Temporal has the event, or already had this order | No |
  | `409` | The order is already closed | No |
  | Other `4xx` | The event is invalid or too large, or the API key is wrong | No |
  | `500` | Temporal can't be reached | Yes |
  | `503` | The order isn't open, usually because it hasn't arrived yet | Yes |

With a key for this receiver, a program can start orders and report deliveries, and
nothing else. If one sender may only do one of them, deploy a receiver for each.

[`receiver.yaml`](./receiver.yaml) runs it as a Knative Service. prokube gives
every Knative Service an address outside the cluster, which needs an API key.

## Deploy

```bash
kubectl apply -k .
kubectl wait ksvc/order-events --for=condition=Ready --timeout=3m
```

[`01-first-workflow`](../01-first-workflow/#deploy) explains the files.
[`knative.yaml`](./knative.yaml) is only there so that kustomize writes the ConfigMap's
name into the Knative Service.

## Try it

Create an API key on the [API Keys page](/pkui/ai-gateway/keys) in the prokube UI:
choose **Authorization: Bearer** and, under **Specific services**, only
`order-events`. The next commands run anywhere, for example on your computer:

```bash
export PROKUBE_API_KEY=<your-api-key>
export EVENTS_URL=https://<your-prokube-domain>/svc/serving/<workspace>/order-events
```

Send an order:

```bash
curl "$EVENTS_URL/orders" -H "Authorization: Bearer $PROKUBE_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"number": "4711", "item": "screws", "amount": 7}'
```

```text
{"run":"order-4711","status":"started"}
```

Send it again: the status is `already known`, and there is still one run. It waits on
the [Workflows page](/pkui/workflows) until you report the delivery:

```bash
curl "$EVENTS_URL/orders/4711/delivery" -H "Authorization: Bearer $PROKUBE_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"amount": 5}'
```

The run ends with `received 5 of 7 x screws`.

If the receiver doesn't answer, look at its log:

```bash
kubectl logs -l serving.knative.dev/service=order-events -c receiver
```

## Other sources

- **A mailbox, a queue such as Kafka, or a system that can't call you:** read it from
  inside the workspace. A pod with the label `access-temporal: "true"` looks for new
  events and starts runs like the receiver does. It needs no API key.
- **Services that can't send an API key, such as GitHub webhooks:** they can't reach a
  receiver yet. Put a tool in between that adds the key.

## Clean up

```bash
kubectl delete ksvc,serviceaccount,configmap -l app=order-events
```

Delete the key on the [API Keys page](/pkui/ai-gateway/keys), and example 03 as its
[README](../03-wait-for-delivery/README.md#clean-up) describes.
