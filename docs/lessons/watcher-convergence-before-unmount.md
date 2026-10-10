# Unmounting before watcher convergence lost a recent edit

An asynchronous synchronization command can return before the backing store contains a local edit. Closing the view immediately can end propagation before the claimed final state is present.

## What happened

The 2026-06-30 [filesystem reproduction report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-30-filesystem-workload-reproduction-report.md) records Redis AFS sync mode missing a just-written edit on immediate unmount; a short wait produced the expected Redis-backed state. Raw `results/reproduction/2026-06-30-fs-workload-repro/redis-afs-sync-edit-smoke.log`. This was an external userspace reproduction; the report did not establish a general convergence deadline, stock admission or compiled replacement.

## Root cause

The caller’s completed local write and the watcher’s completed backing update were different events. The report directly identifies the convergence interval.

## Options and trade-offs

A fixed sleep is cheap and worked for this smoke, but supplies no deadline guarantee. Waiting for the actual backing value or acknowledged generation requires more protocol/observation work and localizes stalled propagation. Making every write synchronous removes this window at per-write latency cost and changes the system’s contract. The current compiled runtime must retain the source’s actual ordering and completion meaning; the stock verifier alone does not establish synchronization progress.

## Decision and rule location

The historical smoke waited before teardown and kept its limited scope. [Design P4/P5 and Measurement](../design.md) owns source ordering and preserved state; [AGENTS.md](../../AGENTS.md) owns honest bounded evidence. Redis AFS is a retired workload source, not a product dependency.

## Notice it early

Observe local completion and backing completion separately, then test immediate teardown. Record the last acknowledged mutation instead of assuming command return or elapsed time implies convergence.
