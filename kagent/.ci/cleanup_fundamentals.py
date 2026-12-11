"""Delete what 01-06-fundamentals.ipynb creates, including the Fetch MCP server."""

from kubectl_delete import main

if __name__ == "__main__":
    main(
        [
            "06-multi-agent/agent.yaml",
            "06-multi-agent/template.yaml",
            "05-agent-with-mcp/agent.yaml",
            "05-agent-with-mcp/template.yaml",
            "../mcp-servers/deploy-upstream-mcp-server/fetch-server.yaml",
            "03-allowed-hosts/agent.yaml",
            "04-injected-credentials/network.yaml",
            "04-injected-credentials/template.yaml",
            "01-basic-agent/agent.yaml",
            "01-basic-agent/template.yaml",
        ],
        extra=[["secret", "demo-api-login"]],
    )
