# CI contributor guide

This guide explains how contributors and automation agents can run the example
suite with `ci/run_all.py` and register new examples in `ci/registry.py`. The
rules that keep CI consistent are in [AGENTS.md](AGENTS.md).

---

## Running CI

Run the suite from a Kubeflow notebook pod with this repository checked out:

```bash
python -m pip install -e ".[ci]"
python ci/run_all.py --interactive
```

`--interactive` asks for each unset environment variable listed below that the
examples in this run need. Except with `--dry-run`, it also offers to create
the Secrets they need: `mlflow-credentials` if it is missing or invalid, and
the provider-key Secrets `anthropic-api-key` and `openai-api-key` of the
examples in the run. The variables apply to this run only and are not written
to disk, while the Secrets stay in the workspace.
An empty answer leaves a variable unset, so CI skips the examples that need
it.

Without `--interactive`, for example on a CI runner, `run_all.py` never
prompts: export the variables before running it, and examples with missing
prerequisites are reported as skipped.

To preview the execution plan without running any examples:

```bash
python ci/run_all.py --dry-run
```

To run some examples only, with their cleanup, pass `--only` with a directory
or example name; it is repeatable, and opt-in flags still apply:

```bash
python ci/run_all.py --only sandboxes --include-sandboxes
```

The examples in the run are those selected by `--only` (all by default) whose
opt-in flag, if any, is set. Pre-flight checks, `--interactive`, and cleanup
cover only these; the other opt-in examples are reported as skipped with the
flag that enables them.

MLflow examples require the `mlflow-credentials` Kubernetes secret. Serving
examples that use external authentication require
`INFERENCE_SERVICE_API_KEY`. MCP server examples require ToolHive in the
cluster, `MCP_API_KEY`, an API key with access to all MCP servers in the
workspace (create it at `https://<your-prokube-domain>/pkui/ai-gateway/keys`),
and `PROKUBE_DOMAIN`, the cluster's external host name (for example
`my-cluster.prokube.cloud`), because they connect through the external MCP
routes.
Sandbox examples run with `--include-sandboxes` in a notebook with sandbox
access (**Allow access to sandboxes** under **Configurations**);
`--include-claude-code` also needs the Secret `anthropic-api-key` described in
`sandboxes/claude-code-worker/claude-code-worker.ipynb`, which `--interactive`
offers to create.
The kagent notebooks run with `--include-kagent` and need kagent 1.0 in the
cluster, `PROKUBE_DOMAIN`, `A2A_API_KEY`, an API key with **Authorization:
Bearer** and **All A2A agents**, and `KAGENT_MODEL_CONFIG`, a model
configuration with tool calling from **Models** on the Agents page.
`01-06-fundamentals` also needs ToolHive; `07-09-integrations` the Secrets
`anthropic-api-key` and `openai-api-key` (it skips the tracing cells, which
need setup in the UI). `10-own-image` runs the prebuilt image from
`kagent/10-own-image/harness.yaml`, or `KAGENT_OWN_IMAGE` if set, an image
built as in `kagent/10-own-image/README.md` and pinned by digest.
Examples with unavailable prerequisites are reported as skipped. Run
`python ci/run_all.py --help` for timeout and opt-in options.

If the notebook was created by hand (not via the JupyterLab UI), it needs the
prokube PodDefault labels `access-ml-pipeline=true` and
`add-minio-service-account-token=true` — without them the s3 and KFP examples
fail instantly with missing `AWS_*` / `KF_PIPELINES_SA_TOKEN`.

Give the notebook at least 2 CPU / 8Gi memory (4 CPU / 16Gi with
`--include-pytorch`). The JupyterLab default of 1Gi gets OOM-killed mid-run,
which also takes down the orchestrator and its report. The full suite with
all opt-ins is verified on three nodes with 12 vCPU / 32 GiB each; on
smaller nodes some serving predictors stay `Pending` on insufficient CPU.

---

## Adding a new example

Register it in the `EXAMPLES` list in `ci/registry.py`. Phase scheduling,
cleanup, dry-run output, credential checks, and environment-mutating ordering
are derived from this entry. An opt-in example also needs its flag in
`OPT_INS`, described below.

```python
Example(
    name="serving/my-new-example",       # display name and result key
    steps=[
        Step("script", "serving/my-new-example/apply.py"),
        # or: Step("notebook", "serving/my-new-example/example.ipynb")
        # chain multiple steps if needed (executed sequentially)
    ],
    phase=1,                             # see Phase rules below
    cleanup="serving/my-new-example/cleanup.py",  # omit if no Kubernetes resources
    opt_in="include_foo",                # omit if always enabled
    mlflow_dependent=False,              # True = skip when MLflow creds absent
    api_key_dependent=False,             # True = skip when INFERENCE_SERVICE_API_KEY is unset
    required_env=[],                     # e.g. ["MCP_API_KEY", "PROKUBE_DOMAIN"]; skip when any is unset
    required_resources=[],               # e.g. ["mcpservers.toolhive.stacklok.dev"];
                                          # skip when the cluster does not serve one
    secrets={},                          # e.g. {"anthropic-api-key": "ANTHROPIC_API_KEY"};
                                          # skip when a Secret is missing
    env_mutating=False,                  # True = pip installs/upgrades packages;
                                          # runs before the rest of its phase (see below)
)
```

### Required cluster resources

List `<plural>.<group>` resource names in `required_resources` when an example
needs a cluster add-on and should be skipped automatically, without an opt-in
flag, when the add-on is missing. Preflight checks them with
`kubectl api-resources`, since notebook service accounts cannot read CRDs.
Use an opt-in flag instead when the add-on may be present but the example is
too expensive to run by default.

### Required environment variables

List credentials an example reads from the environment in `required_env`.
Preflight skips the example when any of them is unset, and `--dry-run` shows
them next to the example. Document new variables in [Running CI](#running-ci).

### Secrets

When an example needs a Secret that the user creates once in the workspace,
list it in `secrets` as `{"<secret-name>": "<KEY>"}`. Preflight skips the
example when the Secret is missing, `--dry-run` shows it next to the example,
and `--interactive` offers to create it with that one key.

### env_mutating flag

Papermill executes each notebook in a separate `python3` kernel process, but
all kernels use the same Python environment and site-packages. CI does not
create an isolated environment for each notebook. If one notebook runs
`pip install --upgrade <pkg>` while another notebook is importing that
package, the concurrent reinstall can corrupt the import (e.g. `ModuleNotFoundError:
No module named 'pandas._libs.internals'` from a partially-replaced
compiled extension).

Set `env_mutating=True` when an example runs an active `pip install` or
`%pip install` command that installs or upgrades packages imported by other
examples in the same phase. Ignore commented-out installation examples.
`run_all.py` runs all `env_mutating` examples in a
phase to completion **before** starting the rest of that phase, instead of
placing everything in the same parallel batch. Prefer avoiding
`pip install --upgrade` in new examples entirely (pin/bake deps into the
notebook image); use `env_mutating=True` only when that is not
possible.

### Phase rules

| Phase | When to use |
|-------|-------------|
| 1 | Self-contained: does not depend on anything else in CI |
| 2 | Submits a KFP pipeline and returns fast; actual run is polled in Phase 4 |
| 3 | Requires a model already registered by the Phase 2 mlflow-mobile-price pipeline |

### Opt-in flag

Use opt-in when an example requires cluster add-ons (KEDA, the Dask Operator,
`postgres-operator`, GPU nodes) that may not be present. Add `include_foo`
and its `--help` text to `OPT_INS` in `ci/registry.py`, and set
`opt_in="include_foo"` on the `Example`. `run_all.py` defines `--include-foo`
from `OPT_INS`.

`--include-shadow` also needs the notebook ServiceAccount to manage
`postgresclusters.postgres-operator.crunchydata.com`, which it can't out of
the box. Patching `ClusterRole/kubeflow-kubernetes-edit` is reverted by
ArgoCD within minutes; a namespaced `Role`/`RoleBinding` on `default-editor`
in the workspace holds instead.

---

## apply.py and cleanup.py

Put CI-only scripts in a hidden `.ci/` folder inside the example, for example
`mcp-servers/build-custom-mcp-server/.ci/cleanup.py`. These automation-only
directories are not needed for interactive notebook usage. `run_all.py` runs
scripts from a `.ci/` folder with the example directory as the working
directory, the same as scripts next to the example. The repository-level
runner stays in `ci/run_all.py`.
Resolve manifests relative to `__file__` so scripts also work standalone.

### cleanup.py — always add when Kubernetes resources are created

Any example that creates Kubernetes resources (InferenceService, Deployment,
Service, CRD instance, …) must have a `cleanup.py` in its directory or its
`.ci/` folder.
CI runs the cleanup scripts of the examples in the run in parallel in a
`finally` block so they execute even on failure. Examples skipped in preflight
never ran, so their cleanup is skipped too. This is best-effort: `_run_cleanup` gives each script a
120s budget and does not fail CI on a non-zero exit or timeout (only a
warning is logged) — cleanup failures are not treated as example failures.

A cleanup script must:
- Delete resources idempotently (`--ignore-not-found`)
- Never raise on failure (print a warning at most)
- Read the namespace from the pod filesystem:

```python
with open("/var/run/secrets/kubernetes.io/serviceaccount/namespace") as f:
    ns = f.read().strip()
```

**Do not** add a `cleanup.py` for examples that only create in-cluster
transient objects managed by KFP (pipeline runs, artifacts) — those are
cleaned up by KFP's own retention policy.

### apply.py — only for serving examples driven by a script

Add an `apply.py` only when the CI execution of a serving example is driven
by a Python script rather than a notebook.  This is the case when:

- The notebook's deploy/test section requires manual inputs that cannot be
  automated, so a separate script owns the full deploy-wait-smoketest cycle.
- The example has no notebook at all.

An `apply.py` must exit non-zero on failure (CI relies on the return code).
It must print a clean error message to stderr and suppress the full traceback:

```python
if __name__ == "__main__":
    try:
        deploy()
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
```

If you add an `apply.py`, always add the matching `cleanup.py` as well.

---

## pk_helpers

`pk_helpers` (source in `src/pk_helpers/`) contains prokube platform utilities
for notebooks and apply scripts. Notebooks load only the required script using
a path relative to the notebook directory, so users do not need to install the
package (this example assumes a notebook one directory below the repository root):

```python
%run -n ../src/pk_helpers/mlflow_credentials.py
```

The `-n` option loads the functions without running the script's command-line
entry point. Interactive cells can then call the required function directly.

CI installs the package during preflight. Standalone `apply.py` scripts install
it automatically if it is not already available, so those scripts can use
normal package imports.

To install the package manually in an activated virtual environment, run:

```bash
python -m pip install -e .
```

### setup_mlflow_credentials

Interactive. Stores MLflow credentials in the `mlflow-credentials` Kubernetes
Secret. First, create a Personal Access Token from `/mlflow/oidc/ui/auth` on
your prokube domain. Then run the setup cell; the script prompts for the MLflow
URI, email address, and token, and creates the Secret:

```python
# Creates the Secret if it doesn't exist.
setup_mlflow_credentials()

# To recreate the secret with new credentials, run:
# setup_mlflow_credentials(rerun=True)
```

If the secret exists, the cell skips setup. Use
`setup_mlflow_credentials(rerun=True)` to replace it. Tag this interactive cell
with `ci-skip`. CI removes it before execution and validates the preconfigured
secret during preflight.

### load_mlflow_credentials

Call this from a notebook that communicates with MLflow directly rather than
through a KFP pipeline. It first uses `MLFLOW_TRACKING_URI`,
`MLFLOW_TRACKING_USERNAME`, and `MLFLOW_TRACKING_PASSWORD` if all three are
set. Otherwise, it reads the `mlflow-credentials` Kubernetes secret. It adds
the resolved values and `MLFLOW_ENABLE_PROXY_MULTIPART_UPLOAD=true` to
`os.environ`, and raises a clear `RuntimeError` if no credentials are
available.

```python
%run -n ../src/pk_helpers/mlflow_credentials.py
load_mlflow_credentials()
```

### require_mlflow_secret

Call this before building or submitting a KFP pipeline whose tasks read MLflow
credentials via `use_secret_as_env(secret_name="mlflow-credentials", ...)`.
It checks that the secret exists before the pipeline is submitted, so a
missing secret produces a clear error in the notebook. Pipeline components
run in separate pods and must read credentials from the Kubernetes secret;
variables set only in the notebook are not available to them.

```python
%run -n ../src/pk_helpers/mlflow_credentials.py
require_mlflow_secret()
```

### get_or_create_api_key

Returns a model-serving API key: the `INFERENCE_SERVICE_API_KEY` env var if
an admin has injected one into the pod, otherwise an interactive prompt
(ask your cluster admin, or use pkui if available on your platform). Call it
from any notebook cell or script that needs an inference API key:

```python
%run -n ../src/pk_helpers/api_key.py
API_KEY = get_or_create_api_key()
```

The notebooks' prompt cannot be answered while CI runs them, so set
`INFERENCE_SERVICE_API_KEY` before the run: enter it when
`ci/run_all.py --interactive` asks for it, or export it, for example on a CI
runner:

```bash
export INFERENCE_SERVICE_API_KEY=<your-api-key>   # ask your admin, or use pkui if available
```

CI validates this in the preflight check and skips `api_key_dependent`
examples if it is unset — mark any new example that calls
`get_or_create_api_key()` with `api_key_dependent=True`.

Agent Gateway serving routes require `aiGateway.controller.enabled=true`.

### MCP helpers

The MCP server examples share
[`mcp-servers/shared/mcp_helpers.py`](../mcp-servers/shared/mcp_helpers.py),
which is not part of `pk_helpers`. `McpSession` is a minimal, dependency-free
MCP client over Streamable HTTP. Use it with `workspace_mcp_url(namespace)` for
the federated workspace endpoint, which needs no API key from inside the
cluster. `connect_when_ready()` retries until Agent Gateway lists any of the
given tool names. On the workspace endpoint, Agent Gateway prefixes tool names
with `<server>_` only when the workspace has more than one MCP server, so pass
both names and derive the prefix from the listed tools in the notebook.

For a server's API-key route, the notebooks build the external URL
`https://<domain>/svc/mcp/<namespace>/<server>` inline. They read the domain and
key from `PROKUBE_DOMAIN` and `MCP_API_KEY` and prompt for them when unset, so
add both to `required_env`.

The MCP notebooks import the helpers by adding their directory to `sys.path`:

```python
import os
import sys
from getpass import getpass

sys.path.insert(0, "../shared")  # MCP helpers (shared by all MCP examples)

import mcp_helpers

session = mcp_helpers.connect_when_ready(
    mcp_helpers.workspace_mcp_url(namespace),
    "search_notes",
    "markdown-notes-example_search_notes",
)
tools = session.list_tools()
prefix = "markdown-notes-example_" if "markdown-notes-example_search_notes" in tools else ""
session.call_tool(f"{prefix}search_notes", {"query": "quota"})

domain = os.environ.get("PROKUBE_DOMAIN") or input("prokube domain: ")
api_key = os.environ.get("MCP_API_KEY") or getpass("MCP API key: ")
server_session = mcp_helpers.connect_when_ready(
    f"https://{domain}/svc/mcp/{namespace}/markdown-notes-example",
    "search_notes",
    api_key=api_key,
)
```

### internal_predict_url / external_predict_url

The helpers detect the cluster generation by checking whether the
`agentgateway-proxy` Service resolves through cluster DNS. Legacy clusters use
the predictor Service internally and the InferenceService's `.status.url`
externally. Clusters with Agent Gateway use its internal and external routes;
these clusters are expected to have `aiGateway.controller.enabled=true`.

- `internal_predict_url(isvc_name, namespace, model_name)` returns the
  **internal, in-cluster** predict URL. Agent Gateway clusters use
  `http://agentgateway-proxy.agentgateway-system.svc.cluster.local/_platform/serving/<namespace>/<isvc-name>/...`;
  legacy clusters use `http://<isvc-name>-predictor.<namespace>.svc.cluster.local/...`.
- `external_predict_url(isvc_url, model_name, protocol="v1")` returns one
  **external** predict URL from an ISVC's `.status.url`. Agent Gateway clusters
  use `https://<domain>/svc/serving/<namespace>/<isvc-name>/...`; legacy
  clusters use the unmodified `/serving` path from `.status.url`.

```python
%run -n ../src/pk_helpers/kserve_url.py
internal_url = internal_predict_url(isvc_name, namespace, model_name)
external_url = external_predict_url(isvc_status_url, model_name)
```

---

## ci-skip cell tag

Tag a notebook cell with `ci-skip` to have CI replace it with a no-op comment
before execution.  Use this **only** for cells that genuinely cannot run
headlessly:

- Cells that require manual input (hardcoded paths, paste-your-token
  placeholders, `input()` calls).
- Interactive widget cells (`ipywidgets`, `ipykernel` display-only code).

**Do not** use `ci-skip` to work around a fixable automation problem.  If a
cell fails because it needs credentials or a namespace, fix it to load those
automatically (see the MLflow credential pattern above).  `ci-skip` is a last
resort, not a convenience.

To tag a cell in JupyterLab: select the cell → Property Inspector (right
panel) → add `ci-skip` under Cell Tags.

In raw notebook JSON the tag appears as:

```json
"metadata": {
    "tags": ["ci-skip"]
}
```
