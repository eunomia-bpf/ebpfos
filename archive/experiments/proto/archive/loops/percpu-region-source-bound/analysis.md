# Metadata capacity and the signed initial index, 2026-10-12

Raw: `results/proto-percpu-region-source-bound-20261012-01/` through `-04/`.
This answers the next question listed by the folio PTE prototype. The earlier
[allocator hint prototype](../../../../../../experiments/proto/archive/loops/percpu-hint-verified-steps/README.md) already
measured cuts in the larger `pcpu_chunk_refresh_hint` closure, including this
helper. This different question leaves the helper's loop intact and measures
which producer bounds admit it. It does not repeat or refine carried-state
encodings. Full-run WK results with the declared native set remain pending
at selection; the historical core inventory marks this body not checked.

The actual source is `mm/percpu.c:365`, with physical signature
`void(chunk *, int *bit_off, int *bits)`. The selected IR contains one loop
and no remaining real callees. In this configured kernel, each metadata
block describes 1,024 allocation bits; one metadata block corresponds to one
physical page. Linux computes the block index with an arithmetic right shift
of the signed input offset. It reads `nr_pages` again at the loop backedge.
It resets `bits` before the first comparison, returns an interior contiguous
hint when eligible, otherwise uses the right-edge hint and adds each next
block's left-free extent. A full free block continues aggregation. Both output
stores and repeated loads remain in their original order.

The unrestricted diagnostic reaches 8,193 jumps after 278,500 processed
instructions, 3,295 states. Bounding only `nr_pages` to 512 reaches the same
jump stop after 151,594 instructions, 2,068 states. Its arithmetic shift still
permits a negative initial index because the caller's nonnegative-offset
fact is absent. These are direct measurements of this body, distinct from
the historical inventory's unmeasured own-body row. Negative objects do not
execute.

Bounding both the capacity and initial offset admits all four original-loop
forms. Work/states are 1,452/87, 6,552/265, 27,096/985 and 109,272/3,865 at
8, 32, 128 and 512 blocks. The one-million limit is unchanged. All four have
238 loaded BPF slots; JIT sizes are 1,192/1,192/1,198/1,198 bytes. Full logs
name `region_scan`, `probe_read` and `probe_write` as independently safe.
The observer's event helper remains private. No source backedge is cut and
no carried values are spilled. The control frame is 48 bytes; the 214,096-byte
private map mostly holds input bytes and diagnostic trace storage.

The diagnostic supplies bounds with unsigned minima after the source loads:
`nr_pages <= capacity` and `0 <= initial_bit_offset <= capacity * 1024`.
They preserve every tested value. The real source allocates `md_blocks` from
the chunk's page count (`pcpu_alloc_chunk` and first-chunk construction), but
this experiment does not recover a uniform maximum, prove all writers or
rewrite any real caller. A production compiler needs those origin and extent
facts in the checked object/argument contract; inserting these arbitrary
private capacities is not a proposed Linux transformation. No behavior is
claimed for invalid offsets, invalid metadata or overlapping output pointers.

There are 528 native requests over 1, 2, 8, 32, 128 and 512 blocks. Starts
are first/middle/last block and the exact end, deduplicated, with local bit
positions 0, 17, 511 and 1,023. Eight bitmap patterns provide allocated and
free blocks, interior hints, suffixes, a suffix/full-block/prefix chain, a
late final hint, alternating blocks, and equal-length interior hints with a
smaller suffix. Metadata hints are derived from those private free-bit arrays.
The independent model selects the advertised interior/right-edge hint, then
counts the actual contiguous free bits across block ends. It does not fold
the source metadata fields to compute an aggregate.

All native original/observation/model results match, including the complete
post-call input image. The native trace has 94,918 events: 60,493 reads and
34,425 writes. All 1,488 admitted compiled requests match both output values
and complete traces: 133,024 events, 84,910 reads and 48,114 writes, zero
errors. The smaller bounded objects run only requests inside their producer
capacity; the 512-block object runs all 528. Longest traces contain 3,588
events and largest returned regions contain 524,288 bits. Trace replay checks
every output store and subsequent output load, and final output values.

All 48 native end-of-array requests reset `bits` to zero without entering
the loop, retaining the original offset. Another 123 requests return a hint
before the input offset: Linux's right-edge fallback does not apply the
interior-hint position test. The test preserves this behavior instead of
assuming the result must be monotonic. Every compiled completion is followed
by completed re-entry and an invalid control-position entry; both leave the
source image, trace and complete diagnostic frame unchanged. Native and eBPF
run in separate KVM guests; no native fallback serves a compiled call.

Attempt one compiles every LLVM/BPF form but the host controller's unbraced
nested loop followed by object close triggers Clang's misleading-indentation
warning. It produces no guest result. Explicit outer braces and a separate
close statement repair the warning without weakening diagnostics or changing
source objects. Attempt two executes successfully at log level four, which
retains work summaries but no named-function successes. Attempt three loads
the exact four positive objects at level five (basic logs plus statistics);
only the last observer success survives. Attempt four uses level six (full
logs plus statistics) and a 64-MiB buffer, retaining all named successes.
Its logs range from 352,497 to 26,646,447 bytes, without saturation. Object
bytes, image, loaded instruction/JIT sizes and all work/state counts match
attempt two. Neither retry executes a source entry; execution stays in two.
All four attempts and their sources remain compressed.

LLVM 18.1.3/BPF v3 and the existing dirty Linux #63 image are identified in
the README and guest records; GCC 13.3.0/binutils 2.42 built that image. Each
guest has four vCPUs and 1 GiB RAM. This is not WK's current L1 image or a
pristine upstream build. The private adapters check scalar reads and permit
writes only to the two output words; this diagnoses arithmetic and loop proof
work, not typed live allocator access, locking, ownership or general equivalence.
No runtime timing, product change, native registration, KOperation, whole-image
batch or isolated WK admission gain is established.
