# The FUSE daemon was assigned slower host cores

Equal CPU counts do not give equal processing capacity on a host with different core classes. Assigning a competing filesystem daemon slower cores can bias a matched comparison.

## What happened

The [July 30 mdtest plan review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-rq2-mdtest-cold-metadata-plan-review.md) found host CPUs 4–7 and 8–11 had different maximum-frequency classes and the proposed FUSE placement used slower cores. The repaired protocol pinned eight guest vCPUs to homogeneous host CPUs 8–15 with distinct core IDs, assigned clients guest 0–3 and FUSE guest 4–7, and reported daemon resources separately. The [plan](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-rq2-mdtest-cold-metadata-experiment-plan.md) states this allocation; subsequent affinity preflight failures supply no mdtest performance result.

## Root cause

The comparison matched thread/core counts without matching the actual host CPU class behind each guest vCPU.

## Options and trade-offs

Use equivalent host core capacity and explicit client/daemon allocation, at measurement preparation effort. Sharing the same four cores tests a different total-resource budget and may starve the daemon; dedicated daemon cores must remain visible in cost reporting. An unpinned run is a valid different configuration but cannot inherit pinned-comparison claims. CPU placement changes neither Linux source nor stock safety; current product speed requires actual equivalent native/compiled runs.

## Decision and rule location

The historical placement plan was corrected and real affinity still had to be verified. [Design Performance and Measurement](../../docs/design.md), [vcpu affinity](vcpu-affinity-control.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own honest hardware scope.

## Notice it early

Inspect host core IDs, frequency classes and actual guest-thread masks before releasing workloads. Compare processing capacity and daemon budget, not only the number of vCPUs.
