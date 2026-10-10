# A volume fork used the checkpoint rather than the dirty live state

A snapshot-based fork can correctly omit changes made after its last checkpoint. Treating it as a copy of the current live object supplies the wrong initial-state oracle.

## What happened

The 2026-06-30 [reproduction report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-30-filesystem-workload-reproduction-report.md) records Redis AFS vol fork taking the source volume’s current checkpoint. A dirty live edit was absent until cp create captured it; the subsequent fork contained the edit. Raw `results/reproduction/2026-06-30-fs-workload-repro/redis-afs-bookmark-fork-smoke.log` and `redis-afs-checkpointed-fork-smoke.log`. These are observed workload semantics, not a claimed faulty fork implementation.

## Root cause

The test’s assumed state frontier differed from the command’s checkpoint frontier, as the report states.

## Options and trade-offs

Explicit checkpointing preserves the declared fork semantics at snapshot/update cost. Forking live state instead needs synchronization and a coherent copy of in-flight mutations; it is a different interface. Ignoring the absent edit hides the oracle mismatch. Current compiled migration must preserve the actual abstract state and source completion frontier; identical bytes in a saved image do not establish current state. Stock access safety and runtime performance remain separate obligations.

## Decision and rule location

The reproduction checkpointed before expecting the edit in a fork. [Design Safety/P5](../design.md) owns preservation of actual abstract state; [AGENTS.md bounded evidence](../../AGENTS.md) owns observation scope. No compiled-runtime migration result was obtained.

## Notice it early

Name the checkpoint and last mutation included by each snapshot, fork or migration. Put a deliberate post-checkpoint edit in the test and verify which state the interface promises.
