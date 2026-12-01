# Live combinations: switching during a run and two Redis instances (jobs 2177, 2179, 2180)

This folder holds the committed records of use case B4 of [the use-case inventory](../../../docs/evaluation/use-cases.md#b4-live-combinations-switching-during-a-run-and-two-redis-instances-jobs-2177-2179-2180): A running service and a second instance of the same program on the same guest cannot get different kernel versions in a stock kernel.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

Committed in the folder: `run.py`, `redis-run.py`, `guest.py`, `redis-guest.py`, `observer.py`, `redis-observer-layout.json`, `job-status.json`.
