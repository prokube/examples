# Run agents on Claude Code and Codex

A harness is the runtime an agent runs on. The examples so far use `default`,
the kagent runtime. The Claude and Codex harnesses run Anthropic's Claude Code
and OpenAI's Codex instead, with the shell and file tools those agents bring.
This example creates one coding agent on each.

## Prerequisites

- For Claude Code: the model configuration `anthropic-haiku` with your own
  Anthropic key, from
  [Your own Anthropic key](../01-basic-agent/README.md#your-own-anthropic-key)
  in [`01-basic-agent`](../01-basic-agent/).
- For Codex: your own OpenAI key, or an OpenAI model an administrator granted
  through AI Gateway. [Deploy](#deploy) covers both.

## How it works

- [`claude-harness.yaml`](./claude-harness.yaml) and
  [`codex-harness.yaml`](./codex-harness.yaml) create the harnesses
  `claude-example` and `codex-example` on the platform's shared workers. Any
  agent in the workspace can use them. The names keep them apart from
  harnesses you create for your own agents.
- [`coder-claude.yaml`](./coder-claude.yaml) and
  [`coder-codex.yaml`](./coder-codex.yaml) are the agents. Their instructions
  are inline instead of in a separate AgentTemplate.
- [`network.yaml`](./network.yaml) allows PyPI. The rules apply to everything
  the agent's shell does, as in [`03-allowed-hosts`](../03-allowed-hosts/).

Claude Code needs an Anthropic model, Codex an OpenAI model that supports the
Responses API. With your own provider key, the platform adds it on the way
out, as in [`01-basic-agent`](../01-basic-agent/).

## Deploy

```bash
kubectl apply -f claude-harness.yaml -f codex-harness.yaml -f network.yaml
```

Or in the UI: create the harnesses on the **Harnesses** tab, and select one
under **Runs on** when you create an agent.

Claude Code, with `anthropic-haiku`:

```bash
sed 's/ANTHROPIC_MODEL_CONFIG/anthropic-haiku/' coder-claude.yaml | kubectl apply -f -
kubectl wait --for=condition=Ready agent.api.kagent.dev/coder-claude --timeout=5m
```

Codex, with your OpenAI key in the Secret `openai-api-key` under the key
`OPENAI_API_KEY`. Create it under **K8s Secrets** in the prokube UI, as in
[`01-basic-agent`](../01-basic-agent/), or from a Lab terminal:

```bash
read -rs KEY && kubectl create secret generic openai-api-key --from-literal=OPENAI_API_KEY="$KEY"; unset KEY
```

Then label it so agents can use it as a credential, and create the
ModelConfig and the agent:

```bash
kubectl label secret openai-api-key prokube.ai/sandbox-credential=true --overwrite
kubectl apply -f openai-model.yaml
sed 's/OPENAI_MODEL_CONFIG/openai-gpt/' coder-codex.yaml | kubectl apply -f -
kubectl wait --for=condition=Ready agent.api.kagent.dev/coder-codex --timeout=5m
```

Or with an OpenAI model an administrator granted through AI Gateway: copy its
model configuration with the Responses format.

```bash
kubectl get modelconfig <granted-model> -o json \
  | jq '.metadata = {name: "codex-model"} | .spec.openAI.apiFormat = "responses"' \
  | kubectl apply -f -
sed 's/OPENAI_MODEL_CONFIG/codex-model/' coder-codex.yaml | kubectl apply -f -
```

## Try it

Open `coder-claude` on the [Agents page](/pkui/kagent), or go straight to
its chat at `https://<your-prokube-domain>/pkui/kagent/<workspace>/coder-claude?tab=chat`,
and ask:

```text
Compute the 40th Fibonacci number in your shell. Then use wget to fetch
https://pypi.org/pypi/requests/json and report the latest version of requests.
Finally try wget https://example.com and show its exact error.
```

For Codex, send the same prompt to `coder-codex` on the
[Agents page](/pkui/kagent), or at
`https://<your-prokube-domain>/pkui/kagent/<workspace>/coder-codex?tab=chat`.

The chat shows each shell command. The answer has 102334155, the latest
version of requests from PyPI, and a `bad address` error for `example.com`,
which is not allowed. The Claude Code image is minimal: it has `bash` and
`wget`, but no Python.

## Clean up

Delete the agents, harnesses, network rules and the OpenAI model
configuration:

```bash
kubectl delete -f coder-claude.yaml -f coder-codex.yaml -f network.yaml --ignore-not-found
kubectl delete -f claude-harness.yaml -f codex-harness.yaml
kubectl delete -f openai-model.yaml --ignore-not-found
kubectl delete modelconfig codex-model --ignore-not-found
```

`anthropic-haiku` and the Secrets with your API keys stay. To delete the
OpenAI key as well, delete the Secret `openai-api-key` under **K8s Secrets**
or with `kubectl delete secret openai-api-key`.
