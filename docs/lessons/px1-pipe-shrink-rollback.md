# Pipe shrink rejection preserves more than queued bytes

The [96-case native KVM prototype](../../experiments/proto/pipe-ring-shrink-rejection/README.md)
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

Source-derived explanation: `pipe_resize_ring` allocates a provisional array
before checking occupied slots; rejection frees only that provisional array.
`pipe_set_size` adjusts per-user accounting first, then reverses it on the
failure path. Before/after snapshots observed restoration, not the internal
transient charge or allocation. Success copies buffers, including stored
methods, while `tmp_page` belongs separately to the parent pipe.

For a compiled layout transition, rollback must preserve both owned objects
and related accounting, and occupancy must follow the source's buffer
structure rather than only byte count. Preserving the old array until
publication retains a usable failure path at temporary allocation cost;
destructive copying would need a separately established inverse. This
extends [separate pipe-cache ownership](px1-pipe-ring-resize-preserves-cache.md)
and the existing [design rollback requirement](../design.md#safety).

[Analysis and adjacent CSV](../../experiments/proto/pipe-ring-shrink-rejection/analysis.md)
cover both raw directories and the first output-field collision, which was
repaired and rerun. Corrected native rejected shrinks took 970–2,540 ns and
successful shrinks 1,640–2,770 ns; guest clock notices and scheduling preclude
a latency guarantee. This is sequential native Linux with resident methods,
not BTF migration, partial-copy failure, eBPF replacement or code retirement.
