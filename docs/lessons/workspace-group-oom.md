# One process OOM killed the whole Workspace

A memory-heavy LLVM or guest process can destroy every lane’s session if the Workspace cgroup is configured to kill the entire group on OOM.

## What happened

The starting lessons attributes whole-Workspace kills to cgroup v2 kubelet `memory.oom.group` and the fix to `singleProcessOOMKill`, spark-manage commit `398111ce`. This is preserved as an inherited operator/infrastructure report in [the review record](../history/2026-10-10-lessons-review.md); that external commit and deployment were not verified by this lane. Repository [implementation](../implementation.md) and [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) address duplicated runs and bounded readers separately.

## Root cause

The reported group policy, rather than just a single process’s allocation, explains the broad kill scope. Inference: duplicate full batches increased the chance of triggering it.

## Options and trade-offs

Increasing all guests’ memory can move pressure to the host and does not solve repeated parsing. Single-process OOM policy limits collateral damage but cannot make a failed run complete. Bounded readers, one full batch and resumable compressed evidence reduce peak usage with orchestration effort. These preserve stock limits and source semantics; there is no runtime kernel performance claim.

## Decision and rule location

[Implementation lane rules](../implementation.md) reserves full runs to WK; [AGENTS.md](../../AGENTS.md) requires honest raw failures. The external kubelet setting remains infrastructure evidence, not a repository rule.

## Notice it early

Inspect cgroup memory events and kill scope after failure. Distinguish compiler rejection from host/Workspace resource loss and retry only missing measurements.

## Related lessons

[duplicate image batches](duplicate-image-batches.md), [workspace dev image](workspace-dev-image.md), [guest output attribution](interleaved-serial-records.md).
