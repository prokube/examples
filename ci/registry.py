"""The CI examples, their prerequisites, and the opt-in flags that gate them."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


@dataclass
class Step:
    """One execution unit within an Example — a notebook or a Python script."""

    kind: Literal["notebook", "script"]
    path: str  # relative to repo root
    extra_args: list[str] = field(default_factory=list)
    # True  → extract KFP run IDs from output (notebooks: broad UUID regex;
    #         scripts: KFP_RUN_ID=<uuid> lines).  Set False for ISVC examples
    #         whose output contains UUIDs that are not KFP run IDs.
    extract_run_ids: bool = True


@dataclass
class Example:
    """One CI example.  Add a new entry to EXAMPLES to include it in CI."""

    name: str
    steps: list[Step]
    phase: int  # 1 = independent  2 = pipeline submit  3 = needs mlflow model
    cleanup: str | None = None  # relative path to cleanup.py, or None
    opt_in: str | None = None  # key of OPT_INS that gates it, e.g. "include_keda"
    mlflow_dependent: bool = (
        False  # skip automatically when MLflow credentials are unavailable
    )
    api_key_dependent: bool = (
        False  # skip automatically when INFERENCE_SERVICE_API_KEY is unset
    )
    required_env: list[str] = field(
        default_factory=list
    )  # skip automatically when any of these environment variables is unset
    required_resources: list[str] = field(
        default_factory=list
    )  # e.g. ["mcpservers.toolhive.stacklok.dev"]; skip when the cluster lacks one
    secrets: dict[str, str] = field(
        default_factory=dict
    )  # {Secret: key}; skip when one is missing, --interactive offers to create it
    env_mutating: bool = False  # run first; modifies the shared Python environment


# Opt-in flags: argparse dest → --help text. run_all.py defines one
# --include-* option per entry; examples name theirs in `opt_in`.
OPT_INS: dict[str, str] = {
    "include_keda": (
        "Include KEDA autoscaling example (opt-in; requires KEDA in the cluster; "
        "runs on CPU)"
    ),
    "include_shadow": (
        "Include minimal-example-shadow-deployment (opt-in; requires CrunchyData "
        "postgres-operator; Istio VirtualService not tested)"
    ),
    "include_dask": "Include notebooks/dask (opt-in; requires the Dask Operator)",
    "include_pytorch": (
        "Include pytorch_lightning examples (opt-in; requires pytorch in the "
        "notebook image)"
    ),
    "include_sandboxes": (
        "Include the sandbox examples except Claude Code (opt-in; requires "
        "sandboxes in the cluster and a Lab with sandbox access)"
    ),
    "include_claude_code": (
        "Include sandboxes/claude-code-worker (opt-in; as --include-sandboxes, "
        "plus the Secret anthropic-api-key; calls the Anthropic API)"
    ),
    "include_kagent": (
        "Include the kagent notebooks (opt-in; requires kagent 1.0 and an A2A "
        "API key; calls model APIs)"
    ),
}


# ─────────────────────────────────────────────────────────────────────────────
# Registration table — add new examples here.
# ─────────────────────────────────────────────────────────────────────────────
EXAMPLES: list[Example] = [
    # ── Phase 1: independent, self-contained ─────────────────────────────────
    Example(
        name="notebooks/dask",
        steps=[Step("notebook", "notebooks/dask/dask_example.ipynb")],
        phase=1,
        opt_in="include_dask",
        # prokube.ai no longer ships the Dask operator (since v1.10.0).
        required_resources=["daskclusters.kubernetes.dask.org"],
        cleanup="notebooks/dask/cleanup.py",
        env_mutating=True,
    ),
    Example(
        name="notebooks/mobile-price-classification",
        steps=[
            Step(
                "notebook",
                "notebooks/mobile-price-classification/mobile-price-classifications.ipynb",
            )
        ],
        phase=1,
    ),
    Example(
        name="mlflow/mlflow-quickstart",
        steps=[Step("notebook", "mlflow/mlflow-quickstart-example.ipynb")],
        phase=1,
        mlflow_dependent=True,
    ),
    Example(
        name="mlflow/mlflow-image-example",
        steps=[Step("notebook", "mlflow/mlflow-image-example.ipynb")],
        phase=1,
        mlflow_dependent=True,
    ),
    Example(
        name="mlflow/mlflow-kfp-example",
        steps=[Step("notebook", "mlflow/mlflow-kfp-example.ipynb")],
        phase=1,
        mlflow_dependent=True,
    ),
    Example(
        name="serving/minimal-s3-model",
        steps=[Step("notebook", "serving/minimal-s3-model/minimal-s3-model.ipynb")],
        phase=1,
        cleanup="serving/minimal-s3-model/cleanup.py",
        api_key_dependent=True,
    ),
    Example(
        name="serving/hf-vllm-completion",
        steps=[
            Step("script", "serving/hf-vllm-completion/apply.py", extract_run_ids=False)
        ],
        phase=1,
        cleanup="serving/hf-vllm-completion/cleanup.py",
    ),
    Example(
        name="serving/kserve-keda-autoscaling",
        steps=[
            Step(
                "script",
                "serving/kserve-keda-autoscaling/apply.py",
                extract_run_ids=False,
            )
        ],
        phase=1,
        opt_in="include_keda",
        cleanup="serving/kserve-keda-autoscaling/cleanup.py",
    ),
    Example(
        name="serving/minimal-example-shadow-deployment",
        steps=[
            Step(
                "script",
                "serving/minimal-example-shadow-deployment/apply.py",
                extract_run_ids=False,
            )
        ],
        phase=1,
        opt_in="include_shadow",
        # prokube.ai is replacing CrunchyData's operator with Percona's.
        required_resources=["postgresclusters.postgres-operator.crunchydata.com"],
        cleanup="serving/minimal-example-shadow-deployment/cleanup.py",
    ),
    Example(
        name="notebooks/mnist-vae",
        steps=[
            Step(
                "script",
                "notebooks/mnist-vae/run_training.py",
                extra_args=["--max_epochs", "3"],
                extract_run_ids=False,
            ),
            Step(
                "notebook",
                "notebooks/mnist-vae/visualizations.ipynb",
                extract_run_ids=False,
            ),
        ],
        phase=1,
        opt_in="include_pytorch",
    ),
    Example(
        name="mcp-servers/deploy-upstream-mcp-server",
        steps=[
            Step(
                "notebook",
                "mcp-servers/deploy-upstream-mcp-server/fetch-server.ipynb",
                extract_run_ids=False,
            )
        ],
        phase=1,
        cleanup="mcp-servers/deploy-upstream-mcp-server/.ci/cleanup.py",
        required_env=["MCP_API_KEY", "PROKUBE_DOMAIN"],
        required_resources=["mcpservers.toolhive.stacklok.dev"],
    ),
    Example(
        name="mcp-servers/build-custom-mcp-server",
        steps=[
            Step(
                "notebook",
                "mcp-servers/build-custom-mcp-server/markdown-notes.ipynb",
                extract_run_ids=False,
            )
        ],
        phase=1,
        cleanup="mcp-servers/build-custom-mcp-server/.ci/cleanup.py",
        required_env=["MCP_API_KEY", "PROKUBE_DOMAIN"],
        required_resources=["mcpservers.toolhive.stacklok.dev"],
    ),
    Example(
        name="sandboxes/parallel-sandboxes",
        steps=[
            Step(
                "notebook",
                "sandboxes/parallel-sandboxes/parallel-sandboxes.ipynb",
                extract_run_ids=False,
            )
        ],
        phase=1,
        opt_in="include_sandboxes",
        cleanup="sandboxes/parallel-sandboxes/.ci/cleanup.py",
        env_mutating=True,
    ),
    Example(
        name="sandboxes/langgraph-data-analysis",
        steps=[
            Step(
                "notebook",
                "sandboxes/langgraph-data-analysis/langgraph-data-analysis.ipynb",
                extract_run_ids=False,
            )
        ],
        phase=1,
        opt_in="include_sandboxes",
        cleanup="sandboxes/langgraph-data-analysis/.ci/cleanup.py",
        env_mutating=True,
    ),
    Example(
        name="sandboxes/mcp-server",
        steps=[
            Step(
                "notebook",
                "sandboxes/mcp-server/sandbox-mcp.ipynb",
                extract_run_ids=False,
            )
        ],
        phase=1,
        opt_in="include_sandboxes",
        cleanup="sandboxes/mcp-server/.ci/cleanup.py",
        required_resources=["mcpservers.toolhive.stacklok.dev"],
        env_mutating=True,
    ),
    Example(
        name="sandboxes/claude-code-worker",
        steps=[
            Step(
                "notebook",
                "sandboxes/claude-code-worker/claude-code-worker.ipynb",
                extract_run_ids=False,
            )
        ],
        phase=1,
        opt_in="include_claude_code",
        cleanup="sandboxes/claude-code-worker/.ci/cleanup.py",
        secrets={"anthropic-api-key": "ANTHROPIC_API_KEY"},
        env_mutating=True,
    ),
    Example(
        name="kagent/01-06-fundamentals",
        steps=[
            Step(
                "notebook",
                "kagent/01-06-fundamentals.ipynb",
                extract_run_ids=False,
            )
        ],
        phase=1,
        opt_in="include_kagent",
        cleanup="kagent/.ci/cleanup_fundamentals.py",
        required_env=["PROKUBE_DOMAIN", "A2A_API_KEY", "KAGENT_MODEL_CONFIG"],
        required_resources=[
            "agents.api.kagent.dev",
            "mcpservers.toolhive.stacklok.dev",
        ],
    ),
    Example(
        name="kagent/07-09-integrations",
        steps=[
            Step(
                "notebook",
                "kagent/07-09-integrations.ipynb",
                extract_run_ids=False,
            )
        ],
        phase=1,
        opt_in="include_kagent",
        cleanup="kagent/.ci/cleanup_integrations.py",
        required_env=["PROKUBE_DOMAIN", "A2A_API_KEY", "KAGENT_MODEL_CONFIG"],
        required_resources=["agents.api.kagent.dev"],
        secrets={
            "anthropic-api-key": "ANTHROPIC_API_KEY",
            "openai-api-key": "OPENAI_API_KEY",
        },
        env_mutating=True,
    ),
    Example(
        name="kagent/10-own-image",
        steps=[
            Step(
                "notebook",
                "kagent/10-own-image.ipynb",
                extract_run_ids=False,
            )
        ],
        phase=1,
        opt_in="include_kagent",
        cleanup="kagent/.ci/cleanup_own_image.py",
        required_env=["PROKUBE_DOMAIN", "A2A_API_KEY", "KAGENT_MODEL_CONFIG"],
        required_resources=["agents.api.kagent.dev"],
    ),
    # ── Phase 2: pipeline submissions (return fast; KFP runs polled in Phase 4)
    Example(
        name="mlflow/mobile-price-classification",
        steps=[
            Step(
                "notebook",
                "mlflow/mobile-price-classification/mlflow-mobile-price-classification.ipynb",
            )
        ],
        phase=2,
        mlflow_dependent=True,
    ),
    Example(
        name="pipelines/lightweight-components",
        steps=[
            Step(
                "notebook",
                "pipelines/lightweight-components/mobile-price-classifications.ipynb",
            )
        ],
        phase=2,
    ),
    Example(
        name="pipelines/lightweight-python-package",
        steps=[
            Step("script", "pipelines/lightweight-python-package/submit-cluster.py")
        ],
        phase=2,
    ),
    Example(
        name="pipelines/minimal-container-components",
        steps=[
            Step("script", "pipelines/minimal-container-components/submit-cluster.py")
        ],
        phase=2,
    ),
    # ── Phase 3: MLflow KServe ISVCs (need model registered by Phase 2) ──────
    Example(
        name="serving/mlflow-kserve-minimal",
        steps=[
            Step(
                "script",
                "serving/mlflow-kserve-minimal/apply.py",
                extract_run_ids=False,
            )
        ],
        phase=3,
        mlflow_dependent=True,
        api_key_dependent=True,
        cleanup="serving/mlflow-kserve-minimal/cleanup.py",
    ),
    Example(
        name="serving/mlflow-kserve-inference-protocols",
        steps=[
            Step(
                "script",
                "serving/mlflow-kserve-inference-protocols/apply.py",
                extract_run_ids=False,
            )
        ],
        phase=3,
        mlflow_dependent=True,
        api_key_dependent=True,
        cleanup="serving/mlflow-kserve-inference-protocols/cleanup.py",
    ),
]

# Cleanup scripts for resources not covered by an Example entry above. Only
# add a path here for a resource CI itself creates — hparam-tuning/minimal-mnist
# has no registered Example (it's a manual `kubectl apply` walkthrough), so its
# cleanup.py doesn't belong here: running it unconditionally on every CI run
# would delete a same-named Katib Experiment a user started manually in the
# shared namespace.
EXTRA_CLEANUP_PATHS: list[str] = []


def select_examples(prefixes: list[str]) -> list[Example]:
    """Return the examples whose name is, or lies under, one of `prefixes`."""
    paths = [prefix.rstrip("/") for prefix in prefixes]
    return [
        ex
        for ex in EXAMPLES
        if any(ex.name == path or ex.name.startswith(path + "/") for path in paths)
    ]


def examples_in_run(only: list[str] | None, opts: dict[str, bool]) -> list[Example]:
    """Return the examples selected by `only` whose opt-in flag, if any, is set."""
    examples = select_examples(only) if only else EXAMPLES
    return [ex for ex in examples if not ex.opt_in or opts.get(ex.opt_in, False)]
