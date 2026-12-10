"""Delete what 10-own-image.ipynb creates."""

from kubectl_delete import main

if __name__ == "__main__":
    main(
        [
            "10-own-image/agent.yaml",
            "10-own-image/network.yaml",
            "10-own-image/template.yaml",
            "10-own-image/harness.yaml",
        ]
    )
