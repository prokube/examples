# Let an agent run code

Every agent on the `default` harness has a shell of its own. To compute,
transform data or call a command-line tool, it runs commands there. This
example creates `analyst`, an agent that answers questions with its shell.

## Prerequisites

- A model configuration with tool calling, from
  [Choose a model](../01-basic-agent/README.md#choose-a-model) in
  [`01-basic-agent`](../01-basic-agent/).
- The `default` harness, from
  [Deploy](../01-basic-agent/README.md#deploy) in the same example.

## How it works

- [`template.yaml`](./template.yaml) tells the agent to answer by running
  commands. The shell is built in, so the template lists no tools.
- [`agent.yaml`](./agent.yaml) runs the template on the `default` harness.

The shell runs inside the agent's sandbox, isolated per conversation. It has
`bash`, `awk`, `wget` and `git`, but no Python. It reaches no host on the
internet; [`03-allowed-hosts`](../03-allowed-hosts/) changes that.

## Deploy

```bash
sed 's/MODEL_CONFIG/<model-config>/' template.yaml | kubectl apply -f -
kubectl apply -f agent.yaml
kubectl wait --for=condition=Ready agent.api.kagent.dev/analyst --timeout=5m
```

## Try it

Open `analyst` on the [Agents page](/pkui/kagent), or go straight to
its chat at `https://<your-prokube-domain>/pkui/kagent/<workspace>/analyst?tab=chat`,
and ask:

```text
What is the sum of all primes below one million?
```

The chat shows the shell command and its output. The answer is 37550402023.

## Clean up

Skip this if you continue with [`03-allowed-hosts`](../03-allowed-hosts/).

```bash
kubectl delete -f agent.yaml -f template.yaml
```
