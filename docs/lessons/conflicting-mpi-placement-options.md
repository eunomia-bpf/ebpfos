# MPI placement options contradicted each other

Individually plausible launcher options can request incompatible placement policies and prevent the workload from starting. A written CPU budget is not an executable placement contract.

## What happened

The [July 30 mdtest implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-rq2-mdtest-cold-metadata-implementation.md) and [plan amendment](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-rq2-mdtest-cold-metadata-plan-review.md) record Open MPI 4.1.6 rejecting --cpu-set 0-3 with --map-by slot as conflicting RANK_FILE and BYSLOT policies. Host source feasibility used taskset -c 0-3 with --map-by core and --bind-to core; direct one/four-rank probes observed CPU 0 and CPUs 0–3. These were host controls; guest placement and mdtest execution still needed independent observation.

## Root cause

The approved command combined two incompatible mapping-policy selectors rather than separating allowed CPUs from rank-to-core placement.

## Options and trade-offs

Use the actual supported launcher combination and read binding reports, with small orchestration effort. Removing all placement options permits uncontrolled scheduling and changes benchmark conditions. A different MPI version needs its own executable contract. None of these setup repairs alters Linux semantics or stock verification; measured product speed requires actual source work after successful launch.

## Decision and rule location

The historical command was amended while preserving the declared client/daemon CPU allocation. [Design Measurement](../design.md), [vcpu affinity control](vcpu-affinity-control.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own actual placement and execution.

## Notice it early

Run the exact complete launcher command with one and maximum ranks before booting an expensive matrix. Record reported bindings and reject errors before interpreting any timing.
