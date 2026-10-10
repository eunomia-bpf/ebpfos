# The benchmark required a privileged global cache drop

A benchmark can block before measurement because it writes the kernel’s global cache-drop control. Running it with privilege changes the environment and can affect unrelated work sharing that kernel.

## What happened

The June 30 [filesystem report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-30-filesystem-workload-reproduction-report.md) timed out TableFS fsbench after `cannot create /proc/sys/vm/drop_caches: Permission denied`; the tool hard-coded that step. Raw: `results/reproduction/2026-06-30-fs-workload-repro/tablefs-fsbench-tablefs-user-smoke.log`. July 1 [individual TableFS runs](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-tablefs-fsbench-individual-workload-reproduction.md) used sudo for the original `echo 3` step and reached actual workload outcomes, including crashes and bad counts. Privilege repaired this setup boundary, not those later failures.

## Root cause

The original tool assumed permission to change a host-wide kernel cache control. The denied write is observed; potential interference with other shared workloads is an inference from the global operation, not a reported incident.

## Options and trade-offs

A dedicated guest with the required privilege preserves the original cold-cache protocol and confines interference, at guest setup cost. Omitting the drop reduces privilege but changes warm/cold conditions and needs matched baseline treatment. Running on a shared host is cheaper but changes other runs’ cache state. None affects stock verifier rules; cache conditions materially affect performance and must not be mixed in an attribution claim.

## Decision and rule location

The old setup was bypassed with privilege, while full TableFS correctness remained unclosed. [AGENTS.md Execution evidence](../../AGENTS.md) owns real guest results and [design Measurement](../design.md) owns matched cache conditions.

## Notice it early

Read benchmark setup commands before the timed body. Record whether a global cache operation succeeded and keep setup failures out of runtime comparisons.
