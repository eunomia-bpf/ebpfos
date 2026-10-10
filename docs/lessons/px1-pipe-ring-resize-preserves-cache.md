# Pipe ring capacity does not enumerate its cached page ownership

The [48-case native KVM prototype](../../experiments/proto/pipe-ring-resize-cache/README.md)
consumed one or two anonymous pages, then resized the empty buffer ring.
All 60 calls, including same-size requests, replaced that array while
preserving the separately cached page identities, order and one-reference
ownership. Twelve cases kept two cached pages while ring size, maximum
usage and `nr_accounted` were each one.

All cache sets survived actual RCU grace. Every later write consumed the
first cached page into a new buffer; when present, the second stayed cached.
All 360,576 returned bytes matched, with 48 EOFs and zero history errors.
Current empty ring slots had NULL operations while the cache still owned
pages. This does not establish absence of callback targets elsewhere.

Inference for migration: replacing a child array is not replacement of all
state reachable from its parent. Preserve `tmp_page` ownership independently
of the `bufs` array and its logical capacity. A queue/capacity count cannot
enumerate the cached storage observed here. This extends
[the empty-pipe cache observation](px1-empty-pipe-page-cache.md), without
changing the migration obligations in [the design](../design.md).

[Analysis and adjacent CSV](../../experiments/proto/pipe-ring-resize-cache/analysis.md)
cover the only directory, `results/px1-pipe-ring-resize-cache-20261010a/`,
with compressed raw retained. Five exact console interruptions, including
TSC instability notices, are preserved in the extract. Native resize costs
were 440–2070 ns; the clock notices and ordered but bounded observations
establish no timing guarantee. The observer takes no page reference and
changes no fields. This sequential control does not execute a BTF layout
migration, occupied/failed resize, eBPF switch or code retirement.

The [occupied-ring shrink control](../history/data/px1-pipe-ring-shrink-rejection-20261010a.md) and [cases](../history/data/px1-pipe-ring-shrink-rejection-20261010a.cases.csv) extend this boundary: two queued file-backed buffers prevent a one-slot shrink even when each carries one byte. The failed shrink retains ring/capacity/accounting, queued page/method/range state and separately cached anonymous pages; a two-slot shrink succeeds and preserves queued history/cache ownership. Wrapped indices and actual RCU grace are included. Tiny queued-byte counts cannot replace slot occupancy, and queue traversal still cannot enumerate the separate cache. No compiled switch, BTF migration or concurrent retirement was tested.
