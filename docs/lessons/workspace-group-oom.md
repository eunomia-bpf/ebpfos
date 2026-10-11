# One process OOM killed the whole Workspace

A memory-heavy LLVM or guest process can destroy every lane’s session if the Workspace cgroup is configured to kill the entire group on OOM.

## What happened

The starting lessons attributes whole-Workspace kills to cgroup v2 kubelet `memory.oom.group` and the fix to `singleProcessOOMKill`, spark-manage commit `398111ce`. This is preserved as an inherited operator/infrastructure report in [the review record](../history/2026-10-10-lessons-review.md); that external commit and deployment were not verified by this lane. Repository [implementation](../implementation.md) and [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) address duplicated runs and bounded readers separately.

The October 11 [early WK checkpoint and CSV](../history/wk-runs/wk-early-ready-20261011T0326.md) observed its diagnostic at 4,507,864 KiB RSS while retaining complete previous per-function rows from a 294-MiB gzip table. WK voluntarily terminated only that diagnostic (143); no OOM or interruption of the sole full controller was observed. The corrected reader streams eight comparison fields for its 32 selected names and stops once found. Its completed KVM output is distinct from the aborted attempt. Large compressed rows can expand to substantial retained state even without a second compiler/image reader; compact projections reduce that avoidable pressure without changing verifier limits.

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
