# A pipe merge flag permits append without exclusive page ownership

Shared page ownership does not make each holder's buffer range or append
permission identical. Preserving only reference counts misses source behavior.

## What happened

On 2026-10-10 [12ae08e99](https://github.com/eunomia-bpf/ebpfos/commit/12ae08e999d2d82517b168bdf81bfc6aa7f91ce0)
published the native observations below. The [analysis](../../experiments/proto/archive/process-versions/splice-moved-page-append/analysis.md)
retains Linux build #63, GCC 13.3.0/GNU ld 2.42 and QEMU 8.2.2.

The [48-case native KVM prototype](../../experiments/proto/archive/process-versions/splice-moved-page-append/README.md)
moved or copied an anonymous pipe buffer to another pipe, optionally with an
earlier `tee` alias. Original descriptors closed before a real destination
write. All 16 small whole-buffer moves appended into the original page; eight
did so with a live alias and two page references. All 24 destination tee
copies and eight full-page moves allocated a different tail page.

Whole moves retained `CAN_MERGE` (16); tee destinations had flag 0. After
original close, both methods had the same one-reference or two-reference
original page. The native writer checks merge permission and available
space, without a uniqueness test at that append point. Shared ownership
alone therefore did not prevent these source-permitted appends.

The alias's stored length stayed fixed in every case, including shared
merges. A one-byte seed followed by a one-byte append returned `#A` at the
moved destination and `#` at its alias, despite sharing the same physical
page. All byte histories matched: 98,688 returned bytes and 96 EOFs. Shared
merging append syscalls took 560–850 ns in these eight guest observations.

Inference for migration: retain shared backing together with each buffer's
own range and flags. A reference count is not a substitute for its append
permission, and a common page pointer does not make two buffer lengths one
field. This extends the
[whole-buffer transfer observation](px1-splice-operations-transfer.md);
it does not modify the architecture in [the design](../../docs/design.md).

[Analysis and adjacent CSV](../../experiments/proto/archive/process-versions/splice-moved-page-append/analysis.md)
cover `results/px1-splice-moved-page-append-20261010a/` (missing declaration
header, no guest) and `results/px1-splice-moved-page-append-20261010b/`
(48 passing KVM cases). Compressed raw remains retained. The observer takes
no page reference and changes no methods or buffer metadata. This measures
sequential native Linux, not concurrent migration, eBPF admission or code
retirement.

## Root cause

Whole-buffer splice retains `CAN_MERGE`, while tee clears it on the copy.
Linux's append point checks that flag and space, not exclusive page ownership.
Both controls can have the same original-page reference count yet make different
append decisions. The alias's independent stored length limits its readable
range even when backing bytes are shared. [Source and complete state/history
checks](../../experiments/proto/archive/process-versions/splice-moved-page-append/analysis.md).

## Options and trade-offs

The migration choices are inferred from this control. Preserving shared backing
and each buffer's range/flags retains the observed Linux history, with alias
discovery and synchronization effort. Requiring uniqueness for all writes is
simpler but changes ordinary append decisions. Treating aliases as one mutable
length exposes bytes the alias did not queue. Copying every shared page costs
memory/bandwidth and needs an argument that sharing remains observably correct;
this sequential anonymous fixture does not supply it. [Design P4/P5 and data
versioning](../design.md) preserves abstract state and typed fields. Eventual
compiled access permission still requires ordinary stock checking. Native
syscall intervals supply no isolated flag cost or compiled migration bound.

## Decision and rule location

The existing [migration and ownership design](../../docs/design.md) owns backing, ranges
and source effects. The [observer](../../experiments/proto/archive/process-versions/splice-moved-page-append/probe.c)
changes none of those fields. The initial missing `page_ref.h` declaration is
already in [the dependency lesson](freestanding-link-dependencies.md), with no
guest for that failure. No migration algorithm or code-retirement rule is
implemented by these resident native controls.

## Notice it early

Pair full moves and tee copies at the same page/reference count, including a
live alias and both small/full-page seeds. Compare every holder's returned
bytes, offset, length and flags after an actual append. Preserve exact console
reassemblies and the failed pre-guest build separately. [Key CSV](../../experiments/proto/archive/process-versions/splice-moved-page-append/measurements.csv).

## Related lessons

[Whole-buffer transfers](px1-splice-operations-transfer.md),
[non-pipe references](pipe-page-reference-count-includes-non-pipe-holders.md),
[empty-pipe caches](px1-empty-pipe-page-cache.md).
