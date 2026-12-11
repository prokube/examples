# CI rules

Rules for changing the CI runner in this folder and the examples' cleanup
scripts. [README.md](README.md) explains how to apply them.

## Files

- `run_all.py`: phases, execution, KFP polling, the report, and the CLI.
- `registry.py`: the examples (`EXAMPLES`) and the opt-in flags (`OPT_INS`).
  Registering an example or an opt-in flag only touches this file.
- `preflight.py`: the prerequisite checks, one `_Check` per kind.
- `interactive.py`: the prompts of `--interactive`.

## Prerequisites

- Declare every prerequisite on the example's `Example` entry:
  `required_env`, `required_resources`, `secrets`, `mlflow_dependent`,
  `api_key_dependent`, or `opt_in`. Do not check prerequisites ad hoc in the
  runner or rely on a notebook failing.
- Every kind of prerequisite is handled in all of these places:
  1. a `_Check` in `preflight.py`, which skips the example with a reason that
     says how to fix it;
  2. `--dry-run` label next to the example;
  3. `--interactive`, which asks for the value or offers to create it, for
     everything a user can provide (not for cluster add-ons);
  4. [Running CI](README.md#running-ci) in the README.

  A new kind of prerequisite is not done until each of these handles it.
- A missing prerequisite is `SKIP`, never `FAIL`. `FAIL` means the example
  itself broke.
- Use `opt_in` for examples that need an add-on our clusters do not install
  by default, or that are expensive. Use `required_resources` to skip
  automatically when a CRD is missing.

## Examples in the run

- The examples in the run are those selected by `--only` whose opt-in flag,
  if any, is set: `examples_in_run()`. Pre-flight, `--interactive`, and
  cleanup all use it. Do not iterate `EXAMPLES` for any of them.

## Interaction

- Prompt only with `--interactive`. Without it, `run_all.py` never reads from
  the terminal.
- Check what can fail early, such as the CI dependencies, before the first
  prompt.
- `--dry-run` changes nothing: no Secrets, no installs, no cluster writes,
  including with `--interactive`.

## Credentials

- Never print a credential, and read secret values with `_masked_input()`.
  Terminal output gets shared, for example in screen shares and pasted logs.
- Good practice, not a requirement: pass secret values to subprocesses
  through stdin rather than as arguments, which other processes can read.
  Anyone who can run CI in a workspace can read its Secrets anyway, so
  existing code that passes them as arguments needs no change.
- Variables entered in `--interactive` only go into the process environment.
  Secrets it creates get the label `prokube.ai/user-secret=true`, so they show
  under K8s Secrets in the prokube UI.

## Cleanup

- Cleanup scripts delete idempotently, never raise, and run only for the
  examples in the run that pass preflight. A skipped example never ran, so
  it must not delete what a user created.
- Do not delete Secrets listed in an example's `secrets`. The user created
  them and other examples may use them.

## Documentation and checks

- Update [README.md](README.md) in the same change as the behavior.
- Check a change with `python ci/run_all.py --dry-run`, with and without the
  flags it affects.
