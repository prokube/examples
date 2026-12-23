# Give an agent MCP tools

This example gives an agent web access through MCP.

Agents could also fetch pages with `wget` in their shell, but only from hosts
you allow, as in [`03-allowed-hosts`](../03-allowed-hosts/), and they get raw
HTML. An MCP server is a separate service for the whole workspace: here the
Fetch server does the web access itself and returns pages as Markdown, so the
agent needs no allowed hosts of its own. MCP servers suit tools that many
agents share, or that need their own network access or credentials.

## Prerequisites

- MCP servers are enabled on your platform (the **MCP Servers** page is
  available).
- A model configuration with tool calling, from
  [Choose a model](../01-basic-agent/README.md#choose-a-model) in
  [`01-basic-agent`](../01-basic-agent/).
- The `default` harness, from
  [Deploy](../01-basic-agent/README.md#deploy) in the same example.
- The Fetch server from
  [`mcp-servers/deploy-upstream-mcp-server`](../../mcp-servers/deploy-upstream-mcp-server/).
  [Deploy](#deploy) starts it if it is not running.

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

Check the tool name: if no MCP server offers it, the agent still starts, just
without the tool. The command under [Deploy](#deploy) lists the available
names.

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

Then create the agent:

```bash
sed 's/MODEL_CONFIG/<model-config>/' template.yaml | kubectl apply -f -
kubectl apply -f agent.yaml
kubectl wait --for=condition=Ready agent.api.kagent.dev/web-researcher --timeout=5m
```

Or in the UI: create the agent and select the Fetch tool under **Tools**.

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
