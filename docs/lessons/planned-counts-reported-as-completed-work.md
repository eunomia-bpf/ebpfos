# Terminal summaries reported planned counts after early failure

A constant planned event count can appear in a failed terminal summary even when the runner stopped before those events. It makes partial execution look more complete than the raw observations support.

## What happened

The July 29 [source-task attempt 2 review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-agent-workspace-source-task-rq1-preflight-attempt-2-review.md) found pytest_runs=6 and concurrent_pairs=1 written unconditionally. Attempt 2 had four task-state records; attempt 1 stopped before concurrency. The repair removed the constant fields and derived counts from raw events. The July 28 [service V2 result review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-v2-result-review.md) likewise separated the planned four states from zero completed states and one failed state. Neither failed run was promoted to a successful result.

## Root cause

Terminal summary generation copied protocol constants instead of recording completed operations. The count defect was independent of the actual workload failure.

## Options and trade-offs

Deriving counts from raw completed events costs small analysis work and permits review of partial runs. Maintaining counters in the runner is also possible but needs updates at the real completion points. Reporting the planned matrix remains useful when labeled expected; accepting it as observed corrupts Linux execution evidence. No verifier change or performance improvement is involved. Today’s compilation, workload and replacement completion must each use their actual results.

## Decision and rule location

The source-task constants were deleted; failed service evidence remained failed. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own honest completion scope.

## Notice it early

Force a stop after the first operation and compare terminal counts with the raw event stream. Distinguish expected, attempted and completed counts.
