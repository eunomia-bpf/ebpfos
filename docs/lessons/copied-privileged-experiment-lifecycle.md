# Each experiment copied its privileged lifecycle

Suite-local cgroup, attachment, child and cleanup code can diverge as new workloads are added. A common directory layout alone does not stop a second execution and completion implementation from appearing.

## What happened

The [July 26 infrastructure audit](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-unified-experiment-infrastructure-audit.md) found repeated lifecycle helpers in 735-line and 949-line case runners and a 24,286-line legacy oracle. The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-unified-experiment-infrastructure-implementation.md) separated workload state machines from a shared mechanism harness; W1, W3 and the Agent matrix passed KVM regressions under `results/experiments/application-file-sharing/20260726T-infra-application-file-sharing-v2/`, `results/experiments/build-action-sandboxing/20260726T-infra-build-action-v1/` and Agent run `20260726T-infra-agent-workspace-v2`. The [suite convergence](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-unified-suite-contract-convergence.md) then found the new FxMark suite copying KVM launch and incompatible completion metadata again; it converged execution and result lifecycle.

## Root cause

The audit identifies copied mechanism operations and overlapping ownership. Inference: divergent fixes were a maintenance hazard; it does not identify an already executed unsafe detach caused by these copies.

## Options and trade-offs

Sharing only attachment, process and cleanup primitives costs refactoring and reduces duplicate fixes while keeping workload semantics explicit. One giant runner saves initial glue but couples unrelated oracles and failures. Separate collectors can remain useful when their subjects differ; forcing arbitrary identical metadata adds effort without safety. These organization changes preserve the workload if actual operations remain unchanged, affect neither stock acceptance nor proven runtime speed, and fit today’s focused C++ compiler plus orchestration boundary.

## Decision and rule location

[AGENTS.md Rule hygiene and Execution evidence](../../AGENTS.md) owns one rule location and actual execution claims; [design Measurement](../design.md) owns native comparison and compiled execution. The historical namei runners were retired, so these repairs do not complete the present compiler.

## Notice it early

Compare a new suite’s launch, attach, wait and cleanup code with existing helpers. Check whether a supposed shared interface is actually used, and retain workload-specific assertions in the suite.
