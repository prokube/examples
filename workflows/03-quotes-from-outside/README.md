# Quotes from outside the cluster

In [`02-collect-quotes`](../02-collect-quotes/), you started the process and sent the
quotes with scripts. In real life, other programs do that: an ERP system needs
something, and a supplier portal or a mailbox passes the quotes on. These programs run
outside prokube.

They can't talk to Temporal directly. From outside, it only lets in people who are
signed in, and somebody with access could end or change every run of the workspace.
This example puts a small web service in between, like a reception desk: it takes a
request or a quote, checks it, and passes it on to the right run. It can do nothing else.

## The parts

You deploy one more pod, next to the worker and the agents of 02. Those stay exactly as
they are:

| Resource | What it is for |
|---|---|
| Knative Service `quote-receiver` | The reception desk: a pod with a small web service, [`receiver.py`](./receiver.py) |
| ConfigMap `quote-receiver-…` | The Python files for this pod |
| ServiceAccount `quote-receiver` | The identity with which the receiver signs in to Temporal |

The systems that would call it are missing here, so you play them:

| Here | In real life |
|---|---|
| `curl` to `/requests` | Your ERP system, which needs something |
| `curl` to `/requests/<number>/quotes` | A supplier portal, or a program that reads a mailbox |

A Knative Service is like a Deployment that also gets a URL, and prokube makes this URL
reachable from outside the cluster and lets in only callers with an API key. The worker
of 02 is a plain Deployment, because nobody has to call it: it asks Temporal for work.

```mermaid
flowchart LR
  E[ERP system, supplier portal] -- HTTPS + API key --> R[quote-receiver] --> T[(Temporal)] <--> W[worker of 02]
```

## How it works

The receiver has one path for each kind of message:

| Message | What the receiver does |
|---|---|
| `POST /requests` | Starts a run with the ID `quotes-<number>` |
| `POST /requests/<number>/quotes` | Sends the quote to this run, as the signal `add_quote` |

Three things matter in every receiver:

- **Find the right run.** The number of the request is part of the run's ID, so a quote
  that arrives a week later finds its run.
- **Expect the same message twice.** Senders repeat a message if they get no answer. The
  receiver never starts a second run for the same number, and the run counts only the
  first quote of each supplier. With `REJECT_DUPLICATE`, Temporal remembers the number
  until it deletes the run, by default 30 days after its end.
- **Tell the sender whether to try again.** Many senders decide it by the status code:

  | Code | Meaning | Try again? |
  |---|---|---|
  | `200` | Temporal has the message, or already had this request | No |
  | `409` | The request is already closed | No |
  | Other `4xx` | The message is invalid or too large, or the API key is wrong | No |
  | `500` | Temporal can't be reached | Yes |
  | `503` | The request isn't open, usually because it hasn't arrived yet | Yes |

  A `200` says that the run has the quote, not that it counts. The run ignores a second
  quote, and one that arrives after the 14 days.

## Deploy

Deploy [`02-collect-quotes`](../02-collect-quotes/README.md#deploy) first, with its
agents. Then the receiver:

```bash
kubectl apply -k .
kubectl wait ksvc/quote-receiver --for=condition=Ready --timeout=3m
```

As for the worker, this creates a ServiceAccount, with which the receiver signs in to
Temporal, and a ConfigMap with the Python files. [`knative.yaml`](./knative.yaml) deploys
nothing. It tells `kubectl apply -k` where a Knative Service names its ConfigMap.

## Try it

Create an API key on the [API Keys page](/pkui/ai-gateway/keys) in the prokube UI:
choose **Authorization: Bearer** and, under **Specific services**, only
`quote-receiver`. The next commands run anywhere, for example on your computer:

```bash
export PROKUBE_API_KEY=<your-api-key>
export RECEIVER_URL=https://<your-prokube-domain>/svc/serving/<workspace>/quote-receiver
```

Be the ERP system and ask two suppliers for a quote:

```bash
curl "$RECEIVER_URL/requests" -H "Authorization: Bearer $PROKUBE_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"number": "4711", "item": "500 aluminium housings", "suppliers": ["alpha", "beta"]}'
```

```text
{"run":"quotes-4711","status":"started"}
```

Send it again: the status is `already known`, and there is still one run. It waits on
the [Workflows page](/pkui/workflows), this time with the real 3 and 14 days.

Be the supplier portal and pass on a quote:

```bash
curl "$RECEIVER_URL/requests/4711/quotes" -H "Authorization: Bearer $PROKUBE_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"supplier": "alpha", "text": "500 housings for EUR 5,900, plus EUR 900 for the tool. Three weeks."}'
```

And the one from beta:

```bash
curl "$RECEIVER_URL/requests/4711/quotes" -H "Authorization: Bearer $PROKUBE_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"supplier": "beta", "text": "EUR 6,450 for all 500, freight included. Nine weeks."}'
```

Both quotes are there, so the run goes on right away. Decide with the script of 02:

```bash
kubectl exec -it deployment/collect-quotes -- uv run choose.py quotes-4711
```

If the receiver doesn't answer, look at its log:

```bash
kubectl logs -l serving.knative.dev/service=quote-receiver -c receiver
```

## Who may send what

With a key for this receiver, a program can send requests and quotes, for every supplier.
It can't decide, read or end a run.

An API key opens every path of the receiver. For a program that may only send quotes,
deploy a second receiver without `/requests`. If suppliers call the receiver themselves,
also check there that nobody sends a quote in the name of another supplier.

## Other ways in

- **A mailbox, a queue such as Kafka, or a system that can't call you:** read it from
  inside the workspace. A pod with the label `access-temporal: "true"` looks for new
  messages and passes them on like the receiver does. It needs no address and no API key.
- **Services that can't send an API key, such as GitHub webhooks:** they can't reach a
  receiver yet. Put a tool in between that adds the key.

## Clean up

```bash
kubectl delete ksvc,serviceaccount,configmap -l app=quote-receiver
```

Delete the key on the [API Keys page](/pkui/ai-gateway/keys), and example 02 as its
[README](../02-collect-quotes/README.md#clean-up) describes.
