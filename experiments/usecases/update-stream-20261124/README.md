# Upstream updates with applications running, and update pauses

This folder holds the committed records of use case A12 of [the use-case inventory](../../docs/evaluation/use-cases.md#a12-upstream-updates-with-applications-running-and-update-pauses): Taking a kernel update normally means a reboot; the record asks whether retained upstream versions can be selected in commit order with HTTP, Redis and PostgreSQL clients running.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

Drivers `tools/eval/composition/update_stream.py`, `high_frequency.py`, `run.py`, `controller.py` (committed); `high-frequency-20261123/phobos-2356/controller.sh` and `hold.sh`; `component-composition/{controls.py,four_family.py,check_claim.py,effects.py,discovery-control.py}`.
