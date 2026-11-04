# Historical workload reproduction and oracle limits

The June–August workload survey repeatedly confused an available artifact, successful setup or passing subset with an executed application contract. These external filesystem and service experiments informed workload selection; they did not compile Linux or establish stock BPF admission. This summary replaces 57 separate workload lessons; the [problem-to-source table](../history/before-2026-10-consolidation.csv) preserves every dated problem and its published evidence.

## What happened

On June 14–16, nginx layout, service termination, updated file contents, redirected build cleanup and ccache log modes required different observations. An indexed backend existing did not mean the selected CLI used it. The retained [compile-through-FUSE report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-16-w4-bulk-fuse-compile-baseline-implementation.md) repaired its mode-dependent cached-result parser; matching objects alone was insufficient. Raw: `results/phase1/20260616T-w4-ccache-bulk-fuse-compile-smoke-v2/`. The [published collection](https://github.com/eunomia-bpf/ebpfos/blob/4505a83a/docs/history/before-2026-10-problems.md) retains the other dated reports.

The June 30 [filesystem reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-30-filesystem-workload-reproduction-report.md) separated checkpoint state from dirty live state, watcher convergence from unmount completion, and mounted-writer database ownership from post-unmount observation. Permissions, read-only defaults, mount adapters and unavailable distributed progress limited the executed subsets. July 1 [Sandlock reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-branchfs-sandlock-workload-reproduction.md) retained four passing allow tests and five failing deny tests after a short-path repair. Raw: `results/reproduction/2026-07-01-official-workloads/sandlock/sandlock-core-named-unix-short-target.log`. Neither subset supplied whole-filesystem conformance.

July's workload extensions encountered stale CLI/error contracts, missing service dependencies, live-network tasks, reference solutions failing their own tests, incomplete cleanup and service responses without reload evidence. Later fixture repairs addressed Spindle's write-only files, shared differential fixtures and DMTCP plugin/backing assumptions. Each is individually recoverable in the [mapping](../history/before-2026-10-consolidation.csv), while [BPF registry cleanup scope](clear-scope-coupled-independent-tests.md) and [runtime migration progress](catchup-success-without-progress.md) retain individual lessons because they bear directly on component ownership and switching. These are historical observations, not newly executed experiments.

## Root cause

Inference across the cited cases: the artifact producer, fixture, adapter, application and observer supplied different contracts. A repaired setup stage or two agreeing outputs could leave the intended operation untested. The individual reports retain distinct causes; there is no inferred common defect in those external systems.

## Options and trade-offs

An unmodified upstream workload offers greater application fidelity but can remain unavailable or negative. A declared adapter or smoke subset costs less and can exercise useful operations, while narrowing the claim. Full independent expected-state and negative-path checks require more fixture work than output equality. Replacing the reference or dropping failed cases changes the oracle. None of these choices affects stock acceptance or demonstrates compiler performance; today's [measurement design](../../docs/design.md#measurement-and-testing) requires compiled closures compared with native Linux separately. Current compiler-specific [oracle mistakes](workload-oracle-boundaries.md) retain their own detailed lesson.

## Decision and rule location

Keep the executed stage and unresolved external outcomes explicit; these retired workloads are not current compiler prerequisites. The historical long-path defect, distributed progress, failed denial and live-network/reference cases remain historically unresolved where the mapping says so. This is an inference about present scope from [design.md](../../docs/design.md), not a repair claim. [AGENTS.md](../../AGENTS.md#execution-evidence) owns current execution evidence.

## Notice it early

Before a large run, establish that the actual artifact builds, the intended tests execute and both successful and denied operations have independent observations. Separate environment failure, application failure and unknown observation. The source table preserves the specific controls that exposed these mistakes.
