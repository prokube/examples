"""Prompt for missing CI prerequisites when run_all.py runs with --interactive."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Callable, Iterable
from getpass import getpass

_ENV_HINTS = {
    "PROKUBE_DOMAIN": "cluster host name, for example my-cluster.prokube.cloud",
    "INFERENCE_SERVICE_API_KEY": "API key with access to the workspace's model servers",
    "MCP_API_KEY": "API key with access to all MCP servers in the workspace",
    "A2A_API_KEY": "API key with access to all agents in the workspace",
    "ANTHROPIC_API_KEY": "Anthropic API key from the Anthropic Console",
    "OPENAI_API_KEY": "OpenAI API key from the OpenAI Platform",
    "KAGENT_MODEL_CONFIG": "model configuration name from Agents > Models",
    "KAGENT_OWN_IMAGE": "langgraph-researcher image pinned by digest",
}
# Not credentials, so they are echoed.
_PLAIN = {"PROKUBE_DOMAIN", "KAGENT_MODEL_CONFIG", "KAGENT_OWN_IMAGE"}


def prompt_for_prerequisites(
    env_names: Iterable[str],
    check_mlflow: Callable[[], tuple[bool, str]] | None,
    secrets: dict[str, str],
) -> None:
    """Ask for unset variables and offer to create missing Secrets.

    ``secrets`` maps each Secret to its key; ``check_mlflow``, if given, adds
    the offer for the MLflow secret. Variables only go into this process's
    environment, which the examples inherit. An empty answer leaves a
    variable unset, so preflight skips the examples that need it.
    """
    _prompt_for_env(env_names)
    for name, key in sorted(secrets.items()):
        _offer_secret(name, key)
    if check_mlflow is not None:
        _offer_mlflow_setup(check_mlflow)
    print()


def _prompt_for_env(env_names: Iterable[str]) -> None:
    # The domain comes first so that the API Keys page can be shown with it.
    for name in sorted(env_names, key=lambda n: (n != "PROKUBE_DOMAIN", n)):
        if os.environ.get(name, "").strip():
            print(f"{name} is already set")
            continue
        prompt = f"{name} ({_ENV_HINTS.get(name, 'leave empty to skip')}): "
        value = (input(prompt) if name in _PLAIN else _masked_input(prompt)).strip()
        if value:
            os.environ[name] = value
        else:
            print(f"  {name} stays unset, so the examples that need it are skipped")
        if name == "PROKUBE_DOMAIN":
            domain = os.environ.get(name, "<your-prokube-domain>")
            print(f"Create API keys at https://{domain}/pkui/ai-gateway/keys")


def _masked_input(prompt: str) -> str:
    """Read a secret from the terminal, echoing ``*`` per character."""
    try:
        import termios
    except ImportError:
        return getpass(prompt)
    if not sys.stdin.isatty():
        return getpass(prompt)

    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    mode = termios.tcgetattr(fd)
    # Without echo and line buffering, but Ctrl-C still raises KeyboardInterrupt.
    mode[3] &= ~(termios.ECHO | termios.ICANON)
    mode[6][termios.VMIN], mode[6][termios.VTIME] = 1, 0
    chars: list[str] = []
    try:
        termios.tcsetattr(fd, termios.TCSADRAIN, mode)
        print(prompt, end="", flush=True)
        while True:
            char = sys.stdin.read(1)
            if char in ("\n", "\r", "\x04", ""):
                break
            if char in ("\x7f", "\b"):
                if chars:
                    chars.pop()
                    print("\b \b", end="", flush=True)
            elif char == "\x15":  # Ctrl-U clears the line, as in getpass
                print("\b \b" * len(chars), end="", flush=True)
                chars.clear()
            elif char.isprintable():
                chars.append(char)
                print("*", end="", flush=True)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)
        print()
    return "".join(chars)


def _offer_secret(name: str, key: str) -> None:
    found = subprocess.run(
        ["kubectl", "get", "secret", name, "-o", "name", "--ignore-not-found"],
        capture_output=True,
        text=True,
    )
    if found.stdout.strip():
        print(f"Secret {name} exists")
        return
    print(f"Secret {name} not found. Enter {key} to create it, or leave empty to skip.")
    value = _masked_input(f"{key} ({_ENV_HINTS.get(key, name)}): ").strip()
    if not value:
        print(f"  {name} is not created, so the examples that need it are skipped")
        return
    # Through stdin, so the value never appears in a process's arguments. The
    # label lists the Secret under K8s Secrets in the prokube user menu.
    manifest = {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": {"name": name, "labels": {"prokube.ai/user-secret": "true"}},
        "stringData": {key: value},
    }
    created = subprocess.run(
        ["kubectl", "create", "-f", "-"],
        input=json.dumps(manifest),
        capture_output=True,
        text=True,
    )
    if created.returncode == 0:
        print(f"  Created Secret {name}")
    else:
        print(f"  Could not create Secret {name}: {created.stderr.strip()}")


def _offer_mlflow_setup(check_mlflow: Callable[[], tuple[bool, str]]) -> None:
    ok, reason = check_mlflow()
    if ok:
        print("MLflow credentials are valid")
        return
    print(f"MLflow: {reason}")
    answer = input("Create or replace the mlflow-credentials secret now? [y/N] ")
    if answer.strip().lower() != "y":
        return
    # A new interpreter can import pk_helpers even if run_all.py installed it
    # after this process started.
    setup = subprocess.run(
        [
            sys.executable,
            "-c",
            "from pk_helpers.mlflow_credentials import main; main()",
            "--rerun",
        ]
    )
    if setup.returncode != 0:
        print("MLflow setup failed, so the MLflow examples will be skipped")
