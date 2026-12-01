# An ext4 mount could still have memory-backed or shared-host storage

A filesystem benchmark can measure host-sharing or memory-backed overlay behavior while appearing to use the expected guest filesystem. The backing chain of the timed path matters as much as its visible mount type.

## What happened

On 2026-08-08 [0b2f127a](https://github.com/eunomia-bpf/ebpfos/commit/0b2f127a) retained a ConfigMap preflight with passing correctness but timed sample trees under a host-shared result root, traversing 9p. A proposed ext4 loop image under virtme /tmp was also rejected because its overlay upper was memory-backed. [The protocol-repair record](https://github.com/eunomia-bpf/ebpfos/blob/0b2f127a/docs/tmp/2026-08-08-kubernetes-configmap-quantitative-protocol-repair.md) distinguished ordinary ConfigMap’s non-memory EmptyDir from projected-volume storage and changed the diagnostic to an explicitly host-disk-backed virtio block device. Host checks/dry-run passed; a fresh KVM preflight was still pending there.

The record retains correctness credit separately from inadmissible local-filesystem timing. This workstream ran no benchmark and created no disk image.

The August 8 [formal ConfigMap review](https://github.com/eunomia-bpf/ebpfos/blob/94f21a66/docs/tmp/2026-08-08-kubernetes-configmap-quantitative-formal01-result-review.md) subsequently validates the repaired raw-virtio/ext4 substrate across 20 modified-kernel KVM boots, with successful guest unmount and host image removal. Raw: results/experiments/kubernetes-configmap-quantitative/20260808T142207Z-w4-quantitative-formal01/. The reported crossover remains scoped to that backing, known-generation payload and preloaded policy; successful substrate repair does not validate the earlier 9p timing.

## Root cause

The timed path’s backing filesystem differed from the source workload, despite its nominal guest location or ext4 label.

## Options and trade-offs

Writing samples in the result root simplifies collection but includes shared-host I/O. A tmpfs-backed loop device preserves an ext4 label while changing the underlying workload. Explicit source-matched backing costs setup/cleanup and storage, while raw logs outside the timer avoid contaminating observations. This is an experiment design choice, not a requirement to recreate old images on today’s shared disk. P4/P6 require equivalent workloads and honest cost attribution; no stock admission follows from these host checks.

## Decision and rule location

[Design Measurement and P4/P6](../../docs/design.md) own matched native workload/performance observations; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest results and disk discipline. The historical protocol records the actual backing chain.

## Notice it early

Follow the timed path through guest mount, virtual device and host backing. Keep correctness results when valid while withdrawing timing claims from the wrong substrate.

## Related lessons

[performance attribution](performance-attribution.md), [workload oracle boundaries](workload-oracle-boundaries.md), [disk pressure](../../docs/dev/lessons/disk-pressure.md).
