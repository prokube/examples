# Call an agent from your code

This example sends a message to an agent from outside the cluster, for example
from an application, a CI job or another agent framework.

## Prerequisites

- `simple-assistant` from [`01-basic-agent`](../01-basic-agent/), deployed.
- Python 3 with `pip`, on any machine that can reach your prokube domain.

## How it works

Agents speak [A2A](https://a2a-protocol.org/). Agent Gateway publishes each
agent at `https://<your-prokube-domain>/svc/a2a/<workspace>/<agent>` and
accepts requests with an API key. Conversations started with the key belong to
the key's owner.

[`a2a_client.py`](./a2a_client.py) sends one `SendStreamingMessage` request and
prints the agent's answer.

## Create an API key

On the [API Keys page](/pkui/ai-gateway/keys) in the prokube UI
(`https://<your-prokube-domain>/pkui/ai-gateway/keys`), select **Create Key**.
Keep **Authorization: Bearer** and, under **Specific services**, select only
`simple-assistant`.

## Try it

```bash
pip install httpx
export A2A_URL=https://<your-prokube-domain>/svc/a2a/<workspace>/simple-assistant
export PROKUBE_API_KEY=<your-api-key>
python a2a_client.py "What can you help me with?"
```

A key for another agent or another workspace is rejected. Use the gateway URL
above rather than the URL in the agent card, which is internal to the cluster.

## Clean up

Delete the key on the [API Keys page](/pkui/ai-gateway/keys).
