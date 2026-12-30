# Quotes from outside the cluster

In [`02-collect-quotes`](../02-collect-quotes/), scripts start the process and send the
quotes. Normally, systems outside the cluster do that. They can't sign in to Temporal, so
this example puts a small web service in between. It takes requests and quotes, and can do
nothing else.

| Part | Here | Normally |
|---|---|---|
| Receiver, [`receiver.py`](./receiver.py) | Knative Service `quote-receiver` | The same |
| Process and agents | Deployed in 02, unchanged | The same |
| Whoever sends a request | You run `curl` | Your ERP system |
| Whoever sends a quote | You run `curl` | A supplier portal, or a program that reads a mailbox |

It is a Knative Service and not a Deployment, because prokube gives every Knative Service
a URL outside the cluster that needs an API key.

## Deploy

Deploy [02](../02-collect-quotes/README.md#deploy) first, then the receiver:

```bash
kubectl apply -k .
kubectl wait ksvc/quote-receiver --for=condition=Ready --timeout=3m
```

## Try it

Create an API key on the [API Keys page](/pkui/ai-gateway/keys): choose
**Authorization: Bearer** and, under **Specific services**, only `quote-receiver`.

```bash
export PROKUBE_API_KEY=<your-api-key>
export RECEIVER_URL=https://<your-prokube-domain>/svc/serving/<workspace>/quote-receiver
```

Start a run, as the ERP system would:

```bash
curl "$RECEIVER_URL/requests" -H "Authorization: Bearer $PROKUBE_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"number": "4711", "item": "500 aluminium housings", "suppliers": ["alpha"]}'
```

Send it again: the answer is `already known`, and there is still only one run. Then send
the quote:

```bash
curl "$RECEIVER_URL/requests/4711/quotes" -H "Authorization: Bearer $PROKUBE_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"supplier": "alpha", "text": "EUR 6,800 in total, three weeks."}'
```

The answer `passed on` means that Temporal has stored the quote. The process decides
whether it counts: it takes the first quote of each supplier until the deadline. A quote
from a supplier who wasn't asked gets a `404`.

Decide with the script of 02:

```bash
kubectl exec -it deployment/collect-quotes -- uv run choose.py quotes-4711
```

For a receiver of your own, see
[Receive Events from Outside the Cluster](https://prokube.ai/docs/development/agentops/workflows.html#receive-events-from-outside-the-cluster).

## Clean up

```bash
kubectl delete ksvc,serviceaccount,configmap -l app=quote-receiver
```

Delete the API key, too.
