# Ordinary build cleanup included experiment results

A cleanup target that removes saved observations along with rebuildable outputs destroys the evidence needed to review a run. Those files have different lifetimes even when both are untracked.

## What happened

The [June 14 source-fetch report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-14-real-workload-fetch-infrastructure.md) and [June 14 build-trace report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-14-real-build-graph-workload-trace.md) record a June 14 review finding: top-level make clean called workload-clean, which removed workload result roots. The repair made workload-clean delete only build/cache outputs, retained results under ordinary clean, and introduced an explicit workload-clean-results operation for `results/workloads/provenance/` and `results/workloads/runs/`. This is an observed destructive target definition; the records do not establish that a particular completed run was actually lost.

## Root cause

The cleanup graph treated recorded measurements as regenerable build products. That lifetime mismatch is directly identified by the review.

## Options and trade-offs

Keeping result deletion explicit preserves evidence at modest orchestration effort. Retaining every raw run indefinitely consumes the shared disk; compressing raw logs and deliberate result retirement manages that cost without copying canonical IR, BTF or images. Rebuilding a deleted run consumes time and cannot recreate transient failures exactly. Cleanup changes neither Linux fidelity nor stock admission, but lost observations prevent credible performance and execution conclusions.

## Decision and rule location

The historical targets separated build cleanup from result deletion. [AGENTS.md Execution evidence](../../AGENTS.md) owns raw observations, and the user’s shared-disk instruction requires compressed outputs.

## Notice it early

Read the cleanup dependency graph before invoking it in a shared checkout. Identify whether each removed path is a reusable build product or the only record of an executed experiment.
