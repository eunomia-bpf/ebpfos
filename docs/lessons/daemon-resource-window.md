# Coarse CPU ticks and pending releases mismeasured daemon work

A short resource window can miss a daemon’s CPU time in coarse process ticks, omit callbacks and exclude deferred releases. The apparent low cost then describes incomplete accounting.

## What happened

The [2026-07-27 publication-control review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-agent-workspace-rq2-publication-control-repair.md) replaced short-window /proc/PID/stat ticks with per-thread schedstat runtime and wait time, added totals over all twelve callbacks and waited for completed releases before both resource snapshots. It separately increased twenty lifecycle samples to 1,000 before publishing tails. The report’s validation was host build/tests; a fresh two-boot KVM control was still required. It does not itself establish the improved resource or performance result.

The subsequent [July 27 control preflight](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-agent-workspace-rq2-control-preflight.md) executed the repaired two-boot protocol under `results/experiments/agent-workspace-rq2-preflight/20260727T-agent-workspace-rq2-control-preflight-v1/`. Its timed FUSE window recorded 22,003 callbacks and 84,646,180 ns of daemon CPU, with release, opened-handle and completed-release counts all 4,012 after quiescence. This supports the particular repaired accounting window; the [formal-v3 review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-agent-workspace-rq2-formal-v3-result-review.md) explicitly limits those daemon-only resources rather than claiming lower total resources for the whole proposed system.

## Root cause

Coarse timing, selected callback counters and asynchronous cleanup did not cover the actual deployed daemon’s full timed work.

## Options and trade-offs

Extending the window makes ticks nonzero but changes the workload. High-resolution per-thread deltas and explicit release completion add observation effort while retaining the same workload. Omitting cached-operation results or background work favors a baseline unfairly. Current P6 comparisons need actual work and matched source; stock admission and Linux fidelity remain separate prerequisites.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) require the claimed operation to be observed. The historical namei route was retired; its diagnostic is not stock compilation or general replacement evidence.

## Notice it early

Check clock resolution against window duration, enumerate all worker threads/callbacks and account for deferred work before taking the final snapshot.
