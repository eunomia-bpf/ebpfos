# Filesystem initialization could continue inside a timed condition

Formatting a filesystem can leave inode-table or journal initialization for later execution. A benchmark started immediately afterward may measure background setup rather than just its named metadata operations.

## What happened

The August 8 [ConfigMap substrate repair](https://github.com/eunomia-bpf/ebpfos/blob/d85a1b9e/docs/tmp/2026-08-08-kubernetes-configmap-quantitative-protocol-repair.md) disabled lazy inode-table and journal initialization and synchronized the mounted ext4 filesystem before any timed condition. It did so while moving from 9p or memory-backed loop storage to a host-disk-backed raw virtio device. This is a reported protocol precaution against a concrete initialization mechanism; no executed asymmetric background-work measurement or quantified slowdown is claimed.

## Root cause

The filesystem setup boundary could leave deferred work after format/mount. The document explains the source of possible timed interference rather than establishing its magnitude.

## Options and trade-offs

Finish required initialization before the shared timing boundary, at pre-run setup cost. Keeping lazy initialization is valid if fresh-filesystem startup is part of the intended workload and both arms receive equivalent state. Arbitrary delays neither prove completion nor preserve a precise boundary. Cache flushing has a different effect and does not replace initialization completion. These choices preserve ext4 behavior and leave stock verifier semantics unchanged; the measured scope must state which setup cost is excluded.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) own matched work and raw failure scope. The historical metadata protocol completed initialization before the timed matrix. This is a measurement choice, not a new compiler admission gate.

## Notice it early

Inspect the format options and deferred-work paths. Separate ready-to-use filesystem measurements from full creation/startup costs and observe completion before release.
