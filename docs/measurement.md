# Measurement

There is one whole-image measurement. Every reported coverage number comes from it (operator, 2026-10-29).

## What is counted

- **The denominator** is the set of C function definitions in the configured kernel image: the ELF function symbols of the AOT image that come from C source. It excludes functions written in assembly source files and compiler-generated aliases. The denominator is fixed for a kernel commit and configuration, and it is printed with every result.
- **Each definition has exactly one tier**, read from the booted image's tier record:
  - **verified**: the upstream verifier accepted its program;
  - **trusted**: it runs as eBPF through the trusted load path;
  - **native**: it keeps its native body.

  Every native definition carries one cause from the shared cause list.
- **A function counts as eBPF only if the image actually booted** in KVM and its BusyBox and evaluation outputs match native Linux.

## How and when it runs

- **One command** produces it, `python3 -m tools.eval measure`. The command builds the AOT image, boots it, compares the outputs and writes `experiments/measure/<YYYY-MM-DD>.csv` with a summary row. No other tool reports whole-image coverage.
- **WK owns the run.** It runs when a schedule item finishes, and otherwise at most once a day.
- **Other lanes and agents do not run whole-image measurements.** They prove a change with focused tests: unit tests and KVM fixtures for the affected functions. They report the functions the change should move, taken from the latest measurement's cause records. The next measurement confirms it.
- **Component census, W2 transaction and per-function verifier runs are diagnostics.** Their numbers are not reported as coverage.

## Changes

The denominator, the tier rules, the cause list and the command change only with the operator's approval and a dated entry in [design/changes.md](design/changes.md).
