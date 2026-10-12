# Populated-page rejection through nested loops, 2026-10-12

Raw: `results/proto-percpu-populated-fit-verified-steps-20261012-01/` and `-02/`.
This answers the next question listed by the fit-helper prototype. Existing
prototypes measured the fit helper and bitmap searches separately, but not
this caller's rejection/restart path. WK's completed native-set ranking remains
pending at selection; this is a selected compiler experiment, not a WK gain.

Linux `mm/percpu.c:1110` has signature
`int(chunk *, int alloc_bits, size_t align, bool pop_only)`. It first checks
the chunk's global hint, then calls the fit scan. With `pop_only` set, it tests
the pages touched by the returned search window. A zero bit denotes an
unpopulated page. The set-bit search finds the next populated page within
that window; if none exists, it returns the window end. Linux converts that
page to a bit offset, resets the candidate size to zero and tries again.
Exhaustion returns `-1`; this helper performs no allocation or metadata write.

The selected closure contains the root, `pcpu_next_fit_region`, `_find_next_bit`
and `_find_next_zero_bit`. The latter two retain TZCNT in the native original.
For eBPF, the saved `163930Z` assembly/cttz plugins apply already landed rules.
No operation or lowering is newly implemented. LLVM inlines four real calls
and promotes the root's two private integer locals. Source metadata and bitmap
loads remain; local loads/stores disappear through ordinary promotion. There
are five natural loops: initial fit, caller retry and three nested loops for
zero-bit search, set-bit search and resumed fit. Basic-block labels identify
their source functions; a read-only LoopInfo report records the depths.

Unsplit code rejects an infinite loop at instruction 266 after 520 processed
instructions, 43 states. The unchanged generic cut removes all five backedges
from a verification unit. Step/group admit at 1,584/92 and 1,647/100 work/states,
with limits unchanged. Loaded code is 1,064/1,127 BPF slots and 5,533/5,818 JIT
bytes. The conservative record is 152 full-width cells/1,216 bytes, including
146 spills. It exceeds the BPF stack but stays in checked map memory. No
storage encoding is refined. The signed 32-bit source result is sign-extended
into the diagnostic result cell; its pending sentinel differs from `-1`.

The 2,688 native requests vary 1, 2, 8, 65, 128 and 512 blocks, eight free-bit
patterns, four request/alignment pairs and seven population patterns, with
both population-check settings. The private constructor derives chunk/block
hints from free-bit intervals. The model computes alignment using division,
uses the actual page-residency vector and restricts each population search
to the candidate window. Patterns include all/none/alternating population,
leading/trailing holes and holes around pages 61–64. No real allocator state
or locking is exercised.

All native original/observer/model results match with unchanged source bytes:
176,019 reads, maximum 7,111 per request. All 5,376 compiled comparisons match
the full saved result and complete ordered trace: 352,038 reads, zero errors.
The 1,570 native failures produce 3,140 full-width negative-result comparisons.
All 1,344 native calls with the check disabled read no population words; global
hint refusal reads only its two source fields. There are 1,302 global refusals,
268 exhausted searches, 693 successes with the check skipped and 425 populated
window successes. No native fallback serves a compiled call.

Single-step execution covers 980 initial-fit edges, 15,780 caller-retry edges,
eight zero-bit edges, eight set-bit edges and 9,393 resumed-fit edges. Every
case's caller-edge count equals the independent model. The 16,048 rejected
windows include 268 whose resumed fit exhausts without another caller backedge.
Both source bitmap loops therefore execute, including the set-bit loop's
multiple word advances. Pending returns total 26,169/1,453, with maxima
2,028/126. Every read prefix matches, and pending returns leave the sentinel
untouched. Completed and invalid control positions preserve source bytes,
trace and complete diagnostic memory.

Run one builds and executes successfully at compact log level four. Run two
loads the exact positive objects on the same image at level six, using a
16-MiB diagnostic buffer. Complete logs are 279,877/291,295 bytes and name the
step, observer and group's own success. All work/state counts and loaded
sizes match run one. This second guest executes no source entry. Both runs,
original/lowered units, compiler plugins and source snapshots remain compressed.

LLVM/image identities and four-vCPU/1-GiB guests are in the README and raw.
The existing dirty image is distinct from WK's current L1 image and pristine
upstream Linux. Private checked read adapters diagnose control flow and scalar
results; typed live objects, locks, ownership, general equivalence and compiled
same-CPU re-entry remain open. No new KOperation, native registration, product
rule, full-image batch, timing or isolated whole-kernel result is established.
