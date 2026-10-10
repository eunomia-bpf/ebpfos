# Registry reuse turned insertion timing into replacement timing

A scalar-versus-batch comparison using the same live target IDs can charge the later arm for replacing existing registrations. The arms then execute different kernel operations even when their path arrays match.

## What happened

The August 8 [setup-batching plan](https://github.com/eunomia-bpf/ebpfos/blob/1d2af5c/docs/tmp/2026-08-08-kubernetes-configmap-setup-batching-plan.md) records review rejecting the same-registry diagnostic because replacement would add per-target synchronize_rcu work to the later arm. Repair used fresh per-arm cgroups and empty registries in five AB/BA pairs. The [functional gate](https://github.com/eunomia-bpf/ebpfos/blob/f899d583/docs/tmp/2026-08-08-target-registration-batch-functional.md) ran those pairs in KVM at results/phase1/20260808T140941Z-target-batch-functional/: scalar 64-target times 618.8–656.1 ms, batch 10.12–13.76 ms, median paired ratio 0.015632935. These are control-helper diagnostics, not the ConfigMap workload or stock product performance.

## Root cause

The proposed second arm inherited the first arm’s registry state. Existing-ID replacement and new-ID insertion have different lifetime work; review identified this state confound before execution.

## Options and trade-offs

Use fresh equivalent registries and clear each arm, with modest setup/cleanup effort. Explicitly compare replacement in both arms if that is the intended workload. Alternating order alone cannot equalize insertion with replacement. Batching reduces repeated user-process coordination while retaining every kernel insertion, at array construction and partial-cleanup effort. This preserves the historical operation contract without changing stock verifier rules or proving current component switching.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own matched work and raw failure scope. The historical diagnostic used distinct empty registries. Today lifecycle state and retirement work belong in each actual matched component operation.

## Notice it early

Record whether each registration creates or replaces an entry. Reconstruct the starting state for both arms rather than assuming identical arguments mean identical work.
