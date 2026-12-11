"""Delete what 07-09-integrations.ipynb creates; the provider-key Secrets stay."""

from kubectl_delete import main

if __name__ == "__main__":
    main(
        [
            "07-harnesses/coder-claude.yaml",
            "07-harnesses/coder-codex.yaml",
            "07-harnesses/network.yaml",
            "07-harnesses/claude-harness.yaml",
            "07-harnesses/codex-harness.yaml",
            "07-harnesses/openai-model.yaml",
            "01-basic-agent/anthropic-model.yaml",
            "01-basic-agent/agent.yaml",
            "01-basic-agent/template.yaml",
        ]
    )
