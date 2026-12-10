# Give an agent MCP tools

This example gives an agent web access through MCP. It uses the Fetch server
from [`mcp-servers/deploy-upstream-mcp-server`](../../mcp-servers/deploy-upstream-mcp-server/)
and the model configuration from [`01-basic-agent`](../01-basic-agent/).

## How it works

prokube publishes all MCP servers of the workspace to kagent as one tool
server, `gateway-mcp`, and names each tool after its server:
`<server>_<tool>`. [`template.yaml`](./template.yaml) binds `gateway-mcp` and
limits the agent to the `fetch` tool of the `fetch-example` server:

```yaml
tools:
- mcp:
    server:
      kind: RemoteMCPServer
      name: gateway-mcp
    tools:
    - fetch-example_fetch
```

A tool name that `gateway-mcp` does not list is ignored: the agent is still
Ready, but has no such tool.

The agent reaches `gateway-mcp` with a workspace key that the platform adds on
the way out; the agent never sees it.

## Deploy

Deploy the Fetch server unless it is already running:

```bash
kubectl apply -f ../../mcp-servers/deploy-upstream-mcp-server/fetch-server.yaml
kubectl wait --for=condition=Ready mcpservers.toolhive.stacklok.dev/fetch-example --timeout=3m
```

kagent lists the new tool, `fetch-example_fetch`, within a few minutes:

```bash
kubectl get remotemcpservers.api.kagent.dev gateway-mcp \
  -o jsonpath='{.status.discoveredTools[*].name}{"\n"}'
```

In the UI, create the agent and select the Fetch tool under **Tools**. With
`kubectl`:

```bash
sed 's/MODEL_CONFIG/<model-config>/' template.yaml | kubectl apply -f -
kubectl apply -f agent.yaml
kubectl wait --for=condition=Ready agent.api.kagent.dev/web-researcher --timeout=5m
```

## Try it

Open `web-researcher` on the [Agents page](/pkui/kagent), or go straight to
its chat at `https://<your-prokube-domain>/pkui/kagent/<workspace>/web-researcher?tab=chat`,
and ask:

```text
Fetch https://prokube.ai and summarize what prokube offers in one sentence.
Include the source URL.
```

The chat shows the tool call and its result.

## Clean up

Skip this if you continue with [`06-multi-agent`](../06-multi-agent/), which reuses
`web-researcher`.

```bash
kubectl delete -f agent.yaml -f template.yaml
```
