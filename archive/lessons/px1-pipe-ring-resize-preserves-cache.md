# Pipe ring capacity does not enumerate its cached page ownership

Replacing an empty child array does not replace every object owned by its
parent. A pipe's ring capacity and queued-byte counts omit separately cached
pages, so treating either as a complete migration inventory loses live state.

## What happened

On 2026-10-10 [ccbddcec](https://github.com/eunomia-bpf/ebpfos/commit/ccbddcec67a60132312b54c2a977706dfbeb4dd0)
published the following experiment.

The [48-case native KVM prototype](../../experiments/proto/archive/process-versions/pipe-ring-resize-cache/README.md)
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

The [producer analysis and key CSV](../../experiments/proto/archive/process-versions/pipe-ring-resize-cache/analysis.md)
retain Linux 7.1.8-b809cfaaf37b-dirty #63, GCC/G++ 13.3.0/GNU ld 2.42,
four-vCPU/512-MiB QEMU 8.2.2 KVM and eight gzip files. Its five exact serial
reassemblies and initial embedded-CRLF publication failure change no numeric
result or guest execution. The [saved data assessment](../history/data/px1-pipe-ring-resize-cache-20261010a.md)
keeps the observer's no-added-reference and live-identity scope explicit.

## Root cause

Inference for migration: replacing a child array is not replacement of all
state reachable from its parent. Preserve `tmp_page` ownership independently
of the `bufs` array and its logical capacity. A queue/capacity count cannot
enumerate the cached storage observed here. This extends
[the empty-pipe cache observation](px1-empty-pipe-page-cache.md), without
changing the migration obligations in [the design](../../docs/design.md).

[Analysis and adjacent CSV](../../experiments/proto/archive/process-versions/pipe-ring-resize-cache/analysis.md)
cover the only directory, `results/px1-pipe-ring-resize-cache-20261010a/`,
with compressed raw retained. Five exact console interruptions, including
TSC instability notices, are preserved in the extract. Native resize costs
were 440–2070 ns; the clock notices and ordered but bounded observations
establish no timing guarantee. The observer takes no page reference and
changes no fields. This sequential control does not execute a BTF layout
migration, occupied/failed resize, eBPF switch or code retirement.

The [occupied-ring shrink control](../history/data/px1-pipe-ring-shrink-rejection-20261010a.md) and [cases](../history/data/px1-pipe-ring-shrink-rejection-20261010a.cases.csv) extend this boundary: two queued file-backed buffers prevent a one-slot shrink even when each carries one byte. The failed shrink retains ring/capacity/accounting, queued page/method/range state and separately cached anonymous pages; a two-slot shrink succeeds and preserves queued history/cache ownership. Wrapped indices and actual RCU grace are included. Tiny queued-byte counts cannot replace slot occupancy, and queue traversal still cannot enumerate the separate cache. No compiled switch, BTF migration or concurrent retirement was tested.

The [later producer analysis](../../experiments/proto/archive/process-versions/pipe-ring-shrink-rejection/analysis.md)
now separately covers both 48-case runs, their writer-label repair and original
failure. That supplemental reading extends the saved first-run assessment;
two queued slots constrain shrink regardless of their tiny byte ranges.
The separate [rollback lesson](px1-pipe-shrink-rollback.md) owns that transition.

## Options and trade-offs

These migration choices are inferred from the [native observations](../../experiments/proto/archive/process-versions/pipe-ring-resize-cache/analysis.md).
Traversing only `bufs` is simple and misses `tmp_page`. Treating ring capacity
as a live-page bound also misses the two-cache/one-slot cases. Dropping cached
references changes later reuse and requires real releases; grace alone does
not release them. Preserving parent cache fields, identities and ownership
independently of child-array migration costs reachability/lifetime analysis
and retains Linux's storage behavior. Source operations still require ordinary
typed bounds and write checks; this native control establishes no BPF admission.
[Design P4/P5, data versions and switching](../../docs/design.md) require complete live
state and rollback. No compiled performance was measured; native intervals
include clock/observer context and establish no migration cost or guarantee.

## Decision and rule location

[Design type-version migration](../../docs/design.md) owns preservation of live owned
state. Linux's [pipe resize](../../kernel/fs/pipe.c) updates the ring while
the [pipe type](../../kernel/include/linux/pipe_fs_i.h) keeps cache fields
separately. The [native observer](../../experiments/proto/archive/process-versions/pipe-ring-resize-cache/probe.c)
records this distinction without changing source fields. A BTF-generated
migration and concurrent compiled retirement remain open; no new rule is added
to the verifier or registration ledger.

## Notice it early

Warm and consume pages before shrinking an empty ring, then compare parent
cache references, child-array identity and capacity independently. Run real
grace, rewrite and verify complete histories. Include occupied wrapped rings
with small byte ranges to distinguish slot pressure from byte pressure. Keep
storage ownership separate from currently queued operations pointers and from
unmeasured physical reclamation.

## Related lessons

[Empty pipe cache](px1-empty-pipe-page-cache.md),
[page reference holders](pipe-page-reference-count-includes-non-pipe-holders.md),
[splice method transfer](px1-splice-operations-transfer.md),
[case input/snapshot collision](case-input-snapshot-name-collision.md).
