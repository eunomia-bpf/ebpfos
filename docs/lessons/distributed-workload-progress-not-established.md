# Two-rank workloads timed out even at minimal scale

A single-process generator pass does not establish distributed workload progress. Reducing the workload can rule out one scale explanation without identifying the underlying stall.

## What happened

The June 30 [DeltaFS reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-30-filesystem-workload-reproduction-report.md) repaired mixed MPI libraries and ran single-rank POSIX generators. The July 1 [minimal diagnostic](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-deltafs-mpirank-minimal-diagnostic.md) used two ranks: large_dir with two directories/two files prepared successfully then timed out during bulk creation; VPIC with one dump and a 1×1×1 grid timed out during dump. Strace attempts also exited 124 and produced no completed file phase. Raw: `results/reproduction/2026-07-01-official-workloads/deltafs-mpirank-minimal-extension/summary.json` and its traces/logs.

## Root cause

The minimum nontrivial multi-rank workload still failed to complete on that host. The report does not identify a deadlock, MPI defect or server configuration root cause; timeout establishes bounded lack of completion, not a proof of permanent nonprogress.

## Options and trade-offs

Instrumenting rank progress and debugging the original protocol preserves the distributed workload at significant effort. A longer timeout is a diagnostic, not a progress fix. Retaining single-process POSIX results is useful but cannot claim the service or distributed path. Today’s compiled Linux runtime must preserve real synchronization and progress independently of stock memory-safety admission; these old native results supply no performance or replacement proof.

## Decision and rule location

The multi-rank/server reproduction remained open historically; single-process generator scope was retained. [AGENTS.md Execution evidence](../../AGENTS.md) owns bounded results; [design Execution and What is proven](../design.md) own faithful execution and remaining proof obligations.

## Notice it early

Record per-rank phase completion and output creation. Test the smallest meaningful distributed case before attributing a timeout to workload size, and keep successful serial controls separate.
