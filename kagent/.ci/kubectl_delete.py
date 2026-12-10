"""Delete the resources of a kagent notebook; shared by its cleanup scripts."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

_KAGENT = Path(__file__).resolve().parents[1]


def _namespace() -> str:
    with open("/var/run/secrets/kubernetes.io/serviceaccount/namespace") as fh:
        return fh.read().strip()


def main(manifests: list[str], extra: list[list[str]] | None = None) -> None:
    """Delete ``manifests`` (relative to kagent/) and named resources, e.g. ``["secret", "x"]``."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dry-run", action="store_true", help="Print commands without executing"
    )
    args = parser.parse_args()

    files = [arg for path in manifests for arg in ("-f", str(_KAGENT / path))]
    commands = [["kubectl", "delete", *files]] + [
        ["kubectl", "delete", *names] for names in extra or []
    ]
    for cmd in commands:
        cmd += ["-n", _namespace(), "--ignore-not-found"]
        if args.dry_run:
            print(f"[dry-run] {' '.join(cmd)}")
            continue
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"WARNING: {result.stderr.strip()}", file=sys.stderr)
        else:
            print(result.stdout.strip() or "deleted (or not found)")
