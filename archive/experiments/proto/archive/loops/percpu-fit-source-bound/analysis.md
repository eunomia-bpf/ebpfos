# Fit windows, argument ranges and verifier work, 2026-10-12

Raw: `results/proto-percpu-fit-source-bound-20261012-01/` and `-02/`.
This answers the next question listed by the metadata-region prototype.
That earlier experiment measured a different helper's signed starting index;
this one measures request/alignment effects and the fit scan's output stores.
The existing prototype READMEs contain no measured `pcpu_next_fit_region`
question. WK's completed native-set ranking remains pending at selection.

The original body is `mm/percpu.c:420`, with compiled signature
`void(chunk *, int alloc_bits, int align, int *bit_off, int *bits)`.
There is one source loop; the real `pcpu_next_hint` logic is already inlined,
without a stub. Linux resets `bits`, tries a cross-block aggregate, tests the
aligned contiguous hint, and otherwise starts an aligned right-edge candidate.
An insufficient partial aggregate falls through to the current block's hints.
An interior hit returns from `first_free` or the earlier scan hint's end;
this can precede the aligned contiguous hint and include allocated gaps.
Exhaustion overwrites the offset with the chunk end but retains the last size.

The unrestricted diagnostic hits 8,193 jumps at 153,034 processed instructions,
1,592 states. Bounding the metadata count to 512 and the initial nonnegative
offset to 512 × 1,024 admits the original loop at 195,480 instructions,
5,661 states. Request bounds reduce work to 160,624/5,189. Adding alignment
bounds gives 160,760/5,202: more facts do not monotonically lower proof work.
The smaller fully bounded 8/32-block controls use 2,930/110 and 12,440/306.
All retain the source backedge; none truncates the scan.

The allocator caller `pcpu_alloc_noprof` validates nonzero size at most
32 KiB, alignment at most one page, and power-of-two alignment. After its
four-byte allocation-unit conversion, the positive numeric ranges are
1–8,192 and 1–1,024. The diagnostic supplies those ranges with unsigned
minimum/maximum operations at argument capture; metadata and initial-offset
bounds use unsigned minima at the original loads. Only the entry's initial
offset load is bounded, not the offset loads following source stores.
These operations leave every tested value unchanged. No actual caller is
rewritten, all-writer inference is not established, and the power-of-two
property is not supplied to the verifier. The private capacities are not a
global Linux maximum. Invalid inputs and output aliasing remain outside scope.

The unchanged generic cut admits unrestricted step/group forms at 592/40
and 660/47. One source backedge returns pending; the group makes up to sixteen
ordinary calls. Its conservative record has 55 cells/440 bytes and 49 spills;
no storage refinement. All source arithmetic, reads and stores remain.
Single steps have 67,355 pending returns, groups 3,648; maxima are 511 and 31.
Every prefix equals native, and the artificial completion marker remains
untouched while pending. Native output is the two integers; the original
function returns void. Done/invalid-state tests preserve the complete map.

The 2,628 native requests use 1, 2, 8, 32, 128 and 512 metadata blocks;
first/middle/last/end starts; local offsets 0, 17, 511 and 1,023; eight free-bit
patterns; and selected request/alignment pairs plus focused threshold cases.
The bitmap-derived model forms exact metadata intervals and computes alignment
with division instead of the source's bit masks. It models a search window,
not an allocation. All original/observation/model outputs and source images
match: 747,284 native events, 464,051 reads and 283,233 writes.

All 16,316 admitted compiled comparisons match those outputs and complete
traces: 3,871,429 events, 2,405,522 reads and 1,465,907 writes, zero errors.
Smaller controls run only requests inside their capacities. Model-labelled
exits cover 1,363 failures, 486 first-free interior hints, 119 scan-end interior
hints, 266 suffixes, 202 aggregate fits and 192 zero-iteration exits. Of 130
requests with discarded aggregates, 22 then choose an interior hint and 108
fail. There are 138 unaligned interior starts, 291 windows wider than the
request, and 95 failed searches retaining nonzero size. Trace replay checks
every output write and subsequent load, including all zero-iteration resets
and the final chunk-end store. Largest traces have 6,405 events.

Run one builds and executes successfully using compact level-four summaries.
Run two loads the exact seven positive objects on the same image at level six
with a 128-MiB diagnostic buffer. It retains independent `region_scan` and
observer successes for each form, plus the group's own success. Logs range
from 102,756 to 55,090,004 bytes, without saturation; all work/state counts
and loaded instruction/JIT sizes match run one. It executes no source entry.
An early extraction read preceded run two's completed output and failed on
its missing return-code file; subsequent extraction succeeds without changing
measurements. Both runs and their source snapshots remain compressed.

LLVM/image identities and four-vCPU/1-GiB guests are recorded in the README
and raw. The existing image is a dirty build, not WK's current L1 image or
pristine upstream Linux. Private adapters check reads and permit stores only
to the two output words. This measures arithmetic and loop verification;
live typed objects, allocator locking, ownership, real caller fact recovery,
general equivalence and compiled runtime re-entry remain open. No new
KOperation, registration, product rule, timing or WK gain is claimed.
