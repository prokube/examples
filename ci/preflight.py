"""Pre-flight: check what the examples in a run need, and decide which to skip."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

from registry import Example

_REPO_ROOT = Path(__file__).resolve().parents[1]


def require_ci_dependencies() -> None:
    """Fail before starting work if the CI-only dependencies are unavailable."""
    try:
        import papermill  # noqa: F401
        from kfp.client import Client  # noqa: F401
    except ImportError as exc:
        raise RuntimeError(
            "CI dependencies are missing. Install them with "
            f'`python -m pip install -e "{_REPO_ROOT}[ci]"`.'
        ) from exc


def ensure_pk_helpers() -> None:
    """Editable-install the pk_helpers package if it is not importable.

    Notebooks and serving apply.py scripts import shared prokube helpers via
    ``from pk_helpers import ...``. Installing the repo editable makes the same
    interpreter used by the CI subprocesses able to resolve those imports.
    """
    try:
        import pk_helpers  # noqa: F401
    except ImportError:
        print("pk_helpers not found — installing repo editable...")
        # --user outside a virtualenv (e.g. in a Kubeflow notebook pod) so the
        # install lands under the persistent $HOME/.local instead of the
        # container image's site-packages, which is wiped on the next pod
        # restart. pip rejects --user inside a virtualenv, hence the guard.
        user_flag = [] if sys.prefix != sys.base_prefix else ["--user"]
        subprocess.run(
            [sys.executable, "-m", "pip", "install", *user_flag, "-e", str(_REPO_ROOT)],
            check=True,
        )
        print("pk_helpers installed.")


def _namespace() -> str:
    with open("/var/run/secrets/kubernetes.io/serviceaccount/namespace") as fh:
        return fh.read().strip()


def check_mlflow_credentials() -> tuple[bool, str]:
    """Return (ok, reason). Checks secret existence then validates with MLflow API."""
    import base64 as _b64
    import json as _json
    import urllib.error
    import urllib.request

    ns = _namespace()
    r = subprocess.run(
        ["kubectl", "get", "secret", "mlflow-credentials", "-n", ns, "-o", "json"],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        return False, (
            "mlflow-credentials secret not found — run the interactive "
            "credential setup cell first"
        )
    try:
        data = _json.loads(r.stdout)["data"]
        uri = _b64.b64decode(data["MLFLOW_TRACKING_URI"]).decode().rstrip("/")
        username = _b64.b64decode(data["MLFLOW_TRACKING_USERNAME"]).decode()
        password = _b64.b64decode(data["MLFLOW_TRACKING_PASSWORD"]).decode()
    except KeyError as exc:
        return (
            False,
            f"mlflow-credentials secret is missing key {exc} — re-run the "
            "interactive credential setup cell",
        )

    if not re.match(r"^https?://", uri):
        return (
            False,
            f"mlflow-credentials secret has a malformed MLFLOW_TRACKING_URI "
            f"({uri!r}) — re-run the interactive credential setup cell and "
            "enter the full https://<domain>/mlflow URL",
        )

    creds = _b64.b64encode(f"{username}:{password}".encode()).decode()
    try:
        req = urllib.request.Request(
            f"{uri}/api/2.0/mlflow/experiments/search?max_results=1",
            headers={"Authorization": f"Basic {creds}"},
        )
        urllib.request.urlopen(req, timeout=8)
        return True, "OK"
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            return False, (
                "MLflow credentials are invalid or the PAT has expired — "
                "re-run the interactive credential setup cell"
            )
        return (
            False,
            f"MLflow API returned HTTP {exc.code} — check MLFLOW_TRACKING_URI in the secret",
        )
    except Exception as exc:  # noqa: BLE001
        return False, f"Could not reach MLflow at {uri}: {exc}"


def _missing_mlflow(examples: list[Example]) -> dict[str, str]:
    """Return {"mlflow-credentials": reason} if the MLflow credentials are unusable."""
    ok, reason = check_mlflow_credentials()
    return {} if ok else {"mlflow-credentials": reason}


def _unset_api_key(examples: list[Example]) -> dict[str, str]:
    """Return {INFERENCE_SERVICE_API_KEY: reason} if the inference API key is unset."""
    if os.environ.get("INFERENCE_SERVICE_API_KEY", "").strip():
        return {}
    return {
        "INFERENCE_SERVICE_API_KEY": (
            "INFERENCE_SERVICE_API_KEY is unset — export a model-serving API key "
            "(ask your cluster admin, or use pkui if available) before running CI"
        )
    }


def _unset_env(examples: list[Example]) -> dict[str, str]:
    """Return {variable: reason} for required environment variables that are unset."""
    required = sorted({var for ex in examples for var in ex.required_env})
    return {
        var: f"{var} is unset — export it before running CI (see ci/README.md)"
        for var in required
        if not os.environ.get(var, "").strip()
    }


def _missing_resources(examples: list[Example]) -> dict[str, str]:
    """Return {resource: reason} for required resources the cluster does not serve.

    Uses API discovery because notebook service accounts cannot read CRDs.
    """
    required = sorted(
        {resource for ex in examples for resource in ex.required_resources}
    )
    if not required:
        return {}
    # Discovery exits non-zero when any aggregated API is unavailable, but
    # still lists everything else, so stdout is used regardless.
    r = subprocess.run(
        ["kubectl", "api-resources", "-o", "name"], capture_output=True, text=True
    )
    served = set(r.stdout.split())
    missing: dict[str, str] = {}
    for resource in required:
        if resource in served:
            continue
        reason = f"{resource} is not available in this cluster (CRD not installed)"
        if r.returncode != 0:
            reason += f"; API discovery reported: {r.stderr.strip()}"
        missing[resource] = reason
    return missing


def _missing_secrets(examples: list[Example]) -> dict[str, str]:
    """Return {Secret: reason} for required Secrets missing from the namespace."""
    owners = {name: ex.name for ex in examples for name in ex.secrets}
    missing: dict[str, str] = {}
    for name in sorted(owners):
        r = subprocess.run(
            [
                "kubectl",
                "get",
                "secret",
                name,
                "-n",
                _namespace(),
                "-o",
                "name",
                "--ignore-not-found",
            ],
            capture_output=True,
            text=True,
        )
        if r.returncode != 0:
            missing[name] = f"cannot read Secret {name}: {r.stderr.strip()}"
        elif not r.stdout.strip():
            missing[name] = (
                f"Secret {name} not found — create it as {owners[name]} describes, "
                "or run with --interactive"
            )
    return missing


class _Check(NamedTuple):
    """One kind of prerequisite."""

    what: str
    needs: Callable[[Example], list[str]]  # the names an example needs
    find_unmet: Callable[[list[Example]], dict[str, str]]  # {unmet name: reason}
    ok: str  # message for a met name


# In order of precedence: an example that misses several prerequisites is
# skipped with the first one's reason, so a missing add-on comes before a key.
_CHECKS = [
    _Check(
        "required cluster resources",
        lambda ex: ex.required_resources,
        _missing_resources,
        "{} is available",
    ),
    _Check(
        "required environment variables",
        lambda ex: ex.required_env,
        _unset_env,
        "{} is set",
    ),
    _Check(
        "required Secrets",
        lambda ex: list(ex.secrets),
        _missing_secrets,
        "Secret {} exists",
    ),
    _Check(
        "MLflow credentials",
        lambda ex: ["mlflow-credentials"] if ex.mlflow_dependent else [],
        _missing_mlflow,
        "MLflow credentials valid",
    ),
    _Check(
        "kserve API key",
        lambda ex: ["INFERENCE_SERVICE_API_KEY"] if ex.api_key_dependent else [],
        _unset_api_key,
        "{} is set",
    ),
]


def check_prerequisites(examples: list[Example]) -> dict[str, str]:
    """Run the checks the examples need, print each outcome, and return {unmet need: reason}.

    Shared by `preflight` (real runs) and `--dry-run`, so contributors can see
    what would be skipped before committing to a full run.
    """
    unmet: dict[str, str] = {}
    for check in _CHECKS:
        names = sorted({name for ex in examples for name in check.needs(ex)})
        if not names:
            continue
        print(f"Pre-flight: checking {check.what}...")
        found = check.find_unmet(examples)
        for name in names:
            if name in found:
                print(f"  [SKIP] {found[name]}")
            else:
                print(f"  [OK] {check.ok.format(name)}")
        unmet.update(found)
    return unmet


def preflight(examples: list[Example]) -> dict[str, str]:
    """Check the CI dependencies and the examples' prerequisites; return {example: skip reason}."""
    require_ci_dependencies()
    ensure_pk_helpers()

    unmet = check_prerequisites(examples)
    skips: dict[str, str] = {}
    for ex in examples:
        needs = [name for check in _CHECKS for name in check.needs(ex)]
        reason = next((unmet[name] for name in needs if name in unmet), None)
        if reason:
            skips[ex.name] = reason
    return skips
