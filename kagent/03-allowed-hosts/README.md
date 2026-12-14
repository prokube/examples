# Allow an agent a few hosts

Agents reach nothing on the internet by default, apart from their model and
MCP servers. This example lets `analyst` from [`02-run-code`](../02-run-code/)
read package data from PyPI and weather data from Open-Meteo, and nothing
else.

## Prerequisites

- `analyst` from [`02-run-code`](../02-run-code/), deployed.

## How it works

[`network.yaml`](./network.yaml) is an EgressPolicy with two hosts:

```yaml
destinations:
- origin: https://pypi.org
- origin: https://api.open-meteo.com
```

[`agent.yaml`](./agent.yaml) references it, so the rules apply to everything
the agent does, including its shell. The platform's egress gateway enforces
them; requests to any other host fail.

## Deploy

```bash
kubectl apply -f network.yaml -f agent.yaml
kubectl wait --for=condition=Ready agent.api.kagent.dev/analyst --timeout=5m
```

Or in the UI: add the hosts under **Network and credentials** on the agent.
Policies that several agents share are managed on the **Egress policies** tab.

## Try it

Start a new chat with `analyst` on the [Agents page](/pkui/kagent), or go straight to
its chat at `https://<your-prokube-domain>/pkui/kagent/<workspace>/analyst?tab=chat`,
and ask:

```text
Use wget to get the latest version of requests from
https://pypi.org/pypi/requests/json and the current temperature in Berlin from
https://api.open-meteo.com/v1/forecast?latitude=52.52&longitude=13.41&current=temperature_2m.
Then try https://example.com and tell me what happened.
```

The PyPI and weather requests succeed; `example.com` fails with
`bad address 'example.com'`.

## Clean up

Skip this if you continue with
[`04-injected-credentials`](../04-injected-credentials/).

```bash
kubectl delete -f agent.yaml -f network.yaml
kubectl delete -f ../02-run-code/template.yaml
```
