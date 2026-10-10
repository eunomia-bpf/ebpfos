# Reported task accuracy omitted an unfinished attempt

A harness summary can cover fewer tasks than the command requested. Its accuracy describes that reported subset; treating it as completion of all requested work erases incomplete attempts.

## What happened

The July 1 [environment/debug suite](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-terminal-bench-env-debug-suite-reproduction.md) requested four tasks but returned three results: two resolved, one unresolved, accuracy 2/3. `amuse-install` reached the oracle script and later exited 255 without a task summary. Raw: `results/reproduction/2026-07-01-official-workloads/terminal-bench-env-debug-oracle-suite/`, with requested tasks in run metadata and partial `sessions/agent.log`. The July 2 [full sample report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-swe-rebench-v2-hf-full-sample-attempt.md) likewise retained an interrupted 4/8 batch without report/exit files, then used completed subset runs to account for all 20 requested sample rows.

## Root cause

Result production did not complete for one requested task. The report identifies the missing summary and exit 255 but does not diagnose that termination. Inference: summaries alone conceal this difference unless compared with the requested set.

## Options and trade-offs

Accounting for requested, attempted, reported and passing tasks preserves the true denominator with little reporting effort. Replaying incomplete tasks costs resources and requires new terminal evidence. Counting missing results as passes is false; counting them as ordinary assertion failures also misstates what ran. This does not require a new provenance gate or change stock admission. Source fidelity and performance claims must retain the actual completed-work scope.

## Decision and rule location

The historical report kept AMUSE incomplete and outside reported accuracy. [AGENTS.md Execution evidence](../../AGENTS.md) owns honest denominators; [design Measurement](../design.md) owns bounded claims.

## Notice it early

Compare requested task IDs with terminal per-task results. Retain incomplete attempts and their logs alongside reported accuracy, rather than silently dropping them.
