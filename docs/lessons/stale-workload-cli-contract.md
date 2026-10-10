# An upstream benchmark called retired CLI commands

A benchmark stored in a source repository can lag behind that same repository’s current command-line interface. Its setup failure or a superficially similar replacement command must be distinguished from an executed unmodified workload.

## What happened

The [July 1 markdown workload](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-redis-afs-md-workload-reproduction.md) records `afs ws import` failing before the benchmark because file-tree import had moved to `afs vol import`. An initial local fallback adaptation then exited zero but produced mismatched grep output using the stale grep command; current explicit workspace selection through `afs fs <workspace> grep` restored matched output at 200 and 1,000 files. Raw: `results/reproduction/2026-07-01-official-workloads/redis-afs-md-workload-adapted/`. The adapted workload was explicitly not credited as the unmodified upstream benchmark.

## Root cause

The retained harness and current CLI disagreed on command names and workspace selection. The report directly records both setup failure and the incorrectly selected grep behavior.

## Options and trade-offs

Updating the adapter can preserve the intended task and output oracle, with source review and maintenance effort. Pinning an older complete harness/tool pair may preserve the original workload but changes versions. Accepting zero exit or silently substituting defaults is cheap and can test the wrong workspace. These are orchestration choices, separate from unmodified Linux compilation, stock admission and runtime speed.

## Decision and rule location

The reproduction kept original errors and labeled current-CLI adaptations explicitly. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own actual subject and oracle scope.

## Notice it early

Check command dispatch and explicit workspace/volume selection before interpreting output. Preserve the first unmodified attempt, and validate the adapted command against the same independent file-content oracle.
