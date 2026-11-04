# Pipe shrink rejection preserves more than queued bytes

Rollback must preserve queue structure, separately owned storage and related
accounting, not only byte contents. A tiny byte count also does not imply
that a smaller buffer ring can hold every occupied slot.

## What happened

On 2026-10-10 [81edbafc](https://github.com/eunomia-bpf/ebpfos/commit/81edbafce69de7bb09b1d7f15fd296c1cc198a4c)
published the following native control on Linux 7.1.8-b809cfaaf37b-dirty #63,
GCC/G++ 13.3.0/GNU ld 2.42 and four-vCPU/512-MiB QEMU 8.2.2 KVM.

The [96-case native KVM prototype](../../experiments/proto/archive/process-versions/pipe-ring-shrink-rejection/README.md)
compared rejected one-slot shrinks with successful two-slot shrinks of an
occupied four-slot pipe ring, including wrapped buffers and one/two separate
cached anonymous pages. All 48 rejected calls returned `EBUSY` and retained
the ring pointer, indices, queued page/range/flag/method state, cached pages
and observed pipe/per-user accounting. Thirty-two rejections had only two
or fourteen queued bytes: byte capacity did not describe occupied slots.

All 48 successful controls replaced the array and reset head/tail to 2/0,
while retaining queued pages and methods, order and separate cached pages.
Both outcomes survived actual RCU grace. All 96 later writes reused the
first anonymous cached page. All 853,344 returned bytes matched, with 96 EOFs
and zero history errors.

## Root cause

Source-derived explanation: `pipe_resize_ring` allocates a provisional array
before checking occupied slots; rejection frees only that provisional array.
`pipe_set_size` adjusts per-user accounting first, then reverses it on the
failure path. Before/after snapshots observed restoration, not the internal
transient charge or allocation. Success copies buffers, including stored
methods, while `tmp_page` belongs separately to the parent pipe.

## Options and trade-offs

For a compiled layout transition, rollback must preserve both owned objects
and related accounting, and occupancy must follow the source's buffer
structure rather than only byte count. Preserving the old array until
publication retains a usable failure path at temporary allocation cost;
destructive copying would need a separately established inverse. This
extends [separate pipe-cache ownership](px1-pipe-ring-resize-preserves-cache.md)
and the existing [design rollback requirement](../../docs/design.md#safety).

These migration choices are inferred from the [native result](../../experiments/proto/archive/process-versions/pipe-ring-shrink-rejection/analysis.md).
Counting only bytes is simpler and fails to describe two occupied one-byte
buffers. Migrating the array alone omits parent caches and per-user charges.
Retaining old state until publication plus undoing provisional accounting
costs temporary storage and an explicit inverse while preserving Linux's
failure behavior. Source typed bounds, target contracts and write authority
still need ordinary verifier checking; no BPF program was admitted here.
The source-derived allocation/charge order is not a measured intermediate
history. Native costs are observed, not compiled-switch performance or a
causal failed/successful speed comparison.

## Decision and rule location

[Analysis and adjacent CSV](../../experiments/proto/archive/process-versions/pipe-ring-shrink-rejection/analysis.md)
cover both raw directories and the first output-field collision, which was
repaired and rerun. Corrected native rejected shrinks took 970–2,540 ns and
successful shrinks 1,640–2,770 ns; guest clock notices and scheduling preclude
a latency guarantee. This is sequential native Linux with resident methods,
not BTF migration, partial-copy failure, eBPF replacement or code retirement.

The native [pipe source](../../kernel/fs/pipe.c) owns its slot check and
accounting reversal; the [observer](../../experiments/proto/archive/process-versions/pipe-ring-shrink-rejection/probe.c)
records before/after state without adding page references or changing fields.
[Design P4/P5 and switching](../../docs/design.md) owns eventual compiled migration
and rollback. The fixture's resident methods are no retirement proof.

## Notice it early

Test wrapped and contiguous slots with tiny and full-page byte ranges, separate
parent caches and external accounting. Compare failure and successful copying,
run actual grace, then use retained methods and check complete histories.
Keep early rejection distinct from partial-copy/allocation failure and sleeping
writer wakeup, which were not tested by these two runs.

## Related lessons

[Pipe ring/cache ownership](px1-pipe-ring-resize-preserves-cache.md),
[case input/snapshot collision](case-input-snapshot-name-collision.md),
[splice method transfer](px1-splice-operations-transfer.md).
