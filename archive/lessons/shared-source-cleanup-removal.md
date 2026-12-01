# A shared cleanup removed another workstream’s route source

Cleanup in a shared source checkout can delete code another workstream still needs, even when that code is outside the cleanup workstream’s current experiment. A successful restoration build does not justify the original deletion.

## What happened

On 2026-10-01, be6ea729’s E3 status records route source deleted by K cleanup and repaired by kernel commit 7dfec6199. That kernel commit at 08:15 UTC restored the route header, fs declarations, generated table and dispatch source. The parent then pinned R’s later b19450ad7 containing the repair; `results/e3-repair-20261001/build.log` compiled it, and `results/e3-20261001T082602Z/` passed the native 30,000-record BusyBox baseline. Replacement and rollback remained unexecuted. The record attributes the deletion to cleanup; this review does not infer which cleanup command removed the files. [Whole E3 repair record](https://github.com/eunomia-bpf/ebpfos/blob/be6ea729/experiments/e3-replace/STATUS.md), [kernel restoration](https://github.com/eunomia-bpf/ebpfos-linux/commit/7dfec6199).

## Root cause

Cleanup ownership did not cover all active users of shared source. Inference: treating another workstream’s needed route as disposable coupled unrelated work and required restoration. [Whole E3 repair record](https://github.com/eunomia-bpf/ebpfos/blob/be6ea729/experiments/e3-replace/STATUS.md), [kernel restoration](https://github.com/eunomia-bpf/ebpfos-linux/commit/7dfec6199).

## Options and trade-offs

Broad deletion is quick but can erase authorized concurrent work. Checking actual owners/users and removing only owned disposable output costs coordination and preserves source. Committed restoration is reviewable repair, while resetting or overwriting a shared checkout can lose further work. Branch copies or canonical-image duplication conflict with this workspace’s main-only/no-copy rules. These are source-management choices with no stock-verifier change or demonstrated performance benefit. [Whole E3 repair record](https://github.com/eunomia-bpf/ebpfos/blob/be6ea729/experiments/e3-replace/STATUS.md), [kernel restoration](https://github.com/eunomia-bpf/ebpfos-linux/commit/7dfec6199).

## Decision and rule location

The needed files were restored and the repair pinned before building. [CONTRIBUTING.md](../../CONTRIBUTING.md) now forbids overwriting another agent’s uncommitted work and requires explicit-path commits; coordinated removal of retired product paths remains a separate authorized operation. [Whole E3 repair record](https://github.com/eunomia-bpf/ebpfos/blob/be6ea729/experiments/e3-replace/STATUS.md), [kernel restoration](https://github.com/eunomia-bpf/ebpfos-linux/commit/7dfec6199).

## Notice it early

Before cleanup, inspect git status and the committed workstream ownership record. Distinguish source needed by another active workstream from your own rebuildable output; retain the real failing build rather than blaming a later restored version. [Whole E3 repair record](https://github.com/eunomia-bpf/ebpfos/blob/be6ea729/experiments/e3-replace/STATUS.md), [kernel restoration](https://github.com/eunomia-bpf/ebpfos-linux/commit/7dfec6199).
