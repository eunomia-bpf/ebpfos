# Build cleanup failed under the redirected directory view

A cleanup traversal can observe a policy’s virtual names rather than the physical build tree it was written to remove. Moving policy attachment changes the filesystem subject of setup and cleanup as well as the measured workload.

## What happened

The [June 15 release-replay implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w1-release-binary-replay-implementation.md) records the first nginx policy rebuild failing with ENOENT during recursive readdir/lstat cleanup after attachment. The repair cleaned rebuild outputs before attaching, then kept actual compilation and output comparison inside the attachment interval. The corrected run `results/phase1/20260615T-parent-key-poc/` passed normalized Redis/nginx binary comparisons. The report does not name a separate raw directory for the initial cleanup failure.

## Root cause

The harness ran physical rebuild preparation through the redirected directory view. The implementation report directly identifies the cleanup traversal and timing as the failure source.

## Options and trade-offs

Preparing the physical tree before attachment is inexpensive and valid for the stated rebuild witness. If cleanup itself belongs to the claimed workload, it must execute with faithful alias/enumeration/deletion behavior, requiring more OS semantics and testing. Ignoring ENOENT could leave stale objects and turn a rebuild into reused output. Today’s compiled Linux must preserve all requested operations; narrowing an old hook fixture supplies neither full Linux equivalence nor stock admission. Performance must include whatever preparation the comparison declares.

## Decision and rule location

The historical witness moved preparation before attachment and retained its limited scope. [Design P4/Measurement](../design.md) owns source operations and declared measurement intervals; [AGENTS.md Product architecture](../../AGENTS.md) owns the complete compiled target.

## Notice it early

Inspect every setup and cleanup operation inside the activation interval. Compare the enumerated name with the object lstat/unlink actually reaches, and ensure rebuildable products really were removed.
