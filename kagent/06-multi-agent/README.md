# Delegate to another agent

This example lets a coordinator hand web research to `web-researcher` from
[`05-agent-with-mcp`](../05-agent-with-mcp/).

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
`transfer_to_agent` tool. The sub-agent runs with its own instructions and
tools inside the coordinator's conversation, so it needs no agent of its own. In the UI, select the template under
**Sub-agents** when you create the coordinator.

## Deploy

The coordinator needs the `web-researcher` template from
[`05-agent-with-mcp`](../05-agent-with-mcp/).

```bash
sed 's/MODEL_CONFIG/<model-config>/' template.yaml | kubectl apply -f -
kubectl apply -f agent.yaml
kubectl wait --for=condition=Ready agent.api.kagent.dev/research-coordinator --timeout=5m
```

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

## Clean up

```bash
kubectl delete -f agent.yaml -f template.yaml
```
