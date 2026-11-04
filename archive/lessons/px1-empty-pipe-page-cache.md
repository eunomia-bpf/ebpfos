# An empty pipe can retain a released page for reuse

Zero queued bytes do not mean a pipe owns no storage. Releasing the final
buffer can transfer its page reference into a cache used by a later write.

## What happened

On 2026-10-10 [73cfba231](https://github.com/eunomia-bpf/ebpfos/commit/73cfba23143cb4f5579ab5297e5caa4342e1c33f)
published the four consumption-order controls. The [analysis](../../experiments/proto/archive/process-versions/pipe-empty-page-cache/analysis.md)
retains Linux build #63, GCC 13.3.0/GNU ld 2.42 and QEMU 8.2.2.

The [72-case native KVM prototype](../../experiments/proto/archive/process-versions/pipe-empty-page-cache/README.md)
consumed anonymous pipe buffers in four orders, with and without a real tee
alias. A pipe releasing its shared buffer while another queue held the page
did not cache it. The final consumer, with a free cache slot and one reference,
retained the page in that pipe's `tmp_page` cache.

All 54 cases with both queues empty kept that original page cached across
native `synchronize_rcu`; the other 18 kept it queued in the alias. Grace
intervals were 3.53228–320.43943 ms. Later original writes reused the page
in 36 cases, and alias writes reused it in the other 36. All 369,360 returned
bytes matched, with 144 EOFs and no history errors. Each new buffer had its
own offset-zero range and merge flag, including reused alias pages whose
earlier tee buffer had no merge flag.

Inference for migration: empty queue counts cannot stand in for absence of
owned storage. The final release can transfer a live page reference to one
pipe's cache, which a later write consumes. Preserving only queued buffers
would omit reachable `tmp_page` fields. The cache contains page pointers,
not buffer operations; storage ownership and future callback targets remain
separate questions. This complements the
[shared append lesson](px1-moved-pipe-page-append.md): append and released-page
reuse have different native preconditions.

[Analysis and adjacent CSV](../../experiments/proto/archive/process-versions/pipe-empty-page-cache/analysis.md)
cover the only directory, `results/px1-pipe-empty-page-cache-20261010a/`,
with compressed raw retained. The observer holds no extra page reference and
changes no cache or buffer fields. The original stays live through each
page-equality comparison, avoiding freed-address reuse as an identity test.
This sequential native control covers available cache slots, not full-cache
eviction, concurrent migration, code retirement or stock BPF admission.
[The design](../../docs/design.md) owns the migration and lifetime obligations.

## Root cause

Linux's anonymous release path caches the final page when its reference count
is one and a cache slot is available. Earlier shared releases drop their
reference instead. Later allocation consumes the owning pipe's cache and
creates new buffer metadata. Queue fields and cache fields therefore describe
different reachable storage. [Source-backed ownership/history analysis](../../experiments/proto/archive/process-versions/pipe-empty-page-cache/analysis.md).

## Options and trade-offs

These migration choices are inferred from the controls. Traversing only queued
buffers is cheap but omits cached live references. Preserving cache fields and
their shared backing costs reachability/lifetime analysis and retains source
state. Treating release as physical freeing fails these observations. Dropping
caches deliberately might reduce migration work but changes allocation/reuse
state and needs an explicit source-equivalence argument; none is supplied here.
Retaining every page indefinitely avoids premature freeing but costs memory
and changes release behavior. [Design P4/P5](../../docs/design.md) preserves abstract
state; stock typed access and Linux lifetime discipline remain separate
requirements. Native syscall/grace windows do not measure compiled migration
or establish a performance bound.

## Decision and rule location

The existing [data-versioning/lifetime design](../../docs/design.md) owns reachable
fields even when queue counts vanish. The [probe](../../experiments/proto/archive/process-versions/pipe-empty-page-cache/probe.c)
observes both cache slots without taking page references. It establishes
one-page, available-slot behavior, with no full-cache eviction or concurrent
migration implementation. Page caches contain no buffer operations pointer;
storage reachability does not close future call targets.

## Notice it early

Observe queue and cache fields after every consumer, grace and rewrite, in
opposite alias consumption orders. Keep pages live during equality comparisons
so freed-address reuse cannot look like object identity. Compare fresh flags,
ranges and complete histories through EOF. [All 75 key records](../../experiments/proto/archive/process-versions/pipe-empty-page-cache/measurements.csv).

## Related lessons

[Shared append permission](px1-moved-pipe-page-append.md),
[page reference baselines](pipe-page-reference-count-includes-non-pipe-holders.md),
[physical page reclamation](unmapped-user-pages-versus-physical-reclamation.md).
