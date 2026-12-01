# Path lookup policy, agent workspaces and a Bazel action sandbox

This folder holds the committed records of use case A9 of [the use-case inventory](../../docs/evaluation/use-cases.md#a9-path-lookup-policy-agent-workspaces-and-a-bazel-action-sandbox): A path-view policy (`namei_ext`) needed new hooks in a modified kernel; build sandboxes use OverlayFS or symlink forests.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

`build-action-20261128/`: `run.py`, `cohort.py`, `report.py`, `prepare.py`, `fetch-bazel.py`, `component-adapter.c`, `overlay-adapter.c`, `lookup_fast.c`, `iterate_dir.c`, `retained-harness.json`; jobs in `jobs/` and `functional-22xx/`.
