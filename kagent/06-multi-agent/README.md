# Delegate to another agent

This example lets a coordinator hand web research to another agent,
`web-researcher` from [`05-agent-with-mcp`](../05-agent-with-mcp/).

## Prerequisites

- The template `web-researcher` from
  [`05-agent-with-mcp`](../05-agent-with-mcp/). The agent `web-researcher`
  itself does not need to be running.

## How it works

[`template.yaml`](./template.yaml) binds the researcher's template as a
sub-agent:

```yaml
tools:
- subAgent:
    name: web_researcher
    description: Researches information on the web and cites the source URL
    templateRef:
      name: web-researcher
```

The coordinator hands the request to `web_researcher` with the built-in
`transfer_to_agent` tool. The sub-agent runs with the researcher's
instructions and tools inside the coordinator's conversation.

## Deploy

```bash
sed 's/MODEL_CONFIG/<model-config>/' template.yaml | kubectl apply -f -
kubectl apply -f agent.yaml
kubectl wait --for=condition=Ready agent.api.kagent.dev/research-coordinator --timeout=5m
```

Or in the UI: when you create the coordinator, select the template
`web-researcher` under **Sub-agents**.

## Try it

Open `research-coordinator` on the [Agents page](/pkui/kagent), or go straight to
its chat at `https://<your-prokube-domain>/pkui/kagent/<workspace>/research-coordinator?tab=chat`,
and ask:

```text
Research https://prokube.ai and summarize what prokube offers in one sentence.
Include the source URL.
```

The chat shows `transfer_to_agent`, the hand-over to `web_researcher`, and
then its `fetch-example_fetch` call.

With Claude models on kagent 1.0.2 and earlier, the first `transfer_to_agent`
call fails with `empty agent_name` and the agent retries it right away. The
answer is not affected; kagent 1.1 fixes this
([kagent-dev/kagent#3389](https://github.com/kagent-dev/kagent/pull/3389)).

## Clean up

```bash
kubectl delete -f agent.yaml -f template.yaml
```
