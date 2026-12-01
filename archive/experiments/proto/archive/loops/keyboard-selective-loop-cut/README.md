# Keep the finite bitmap-word loop inside a keyboard step

## Question

Can `do_compute_shiftstate` keep its source-bounded bitmap-word search as an
ordinary loop inside each verified step, cutting only the selected-key loop?
The [earlier keyboard prototype](../keyboard-shift-verified-steps/README.md)
measures cutting both loops. The [earlier bitmap control](../../../../../../experiments/proto/archive/loops/bitmap-word-loop/README.md)
measures load-only caller bounds, not this actual caller, source writes or
selective suspension. Both compared forms here use the same previously
measured local SSA load forwarding, to isolate the cut choice.

WK's current BusyBox blockers/next layer and existing READMEs were checked.
The newly listed next-layer functions are not recorded loop failures in the
saved worklist. `184705Z` records this keyboard body as `loop_bound` on 841
overlapping BusyBox paths; this historical reach is not a prediction of
admission gain. [Selection](priority.csv).

## Setup

Reuse only the small compressed canonical extraction and already lowered
selected module in `results/proto-keyboard-shift-20261013-01/`: actual
`do_compute_shiftstate` and `_find_next_bit`, with the existing MC/count
lowering of the helper's bit-count instruction. Native executes the original
body with its actual instruction and helper call. There is no new assembly
rule, native registration or KOperation. Canonical IR/BTF/images stay in place.

C++ [shape.cpp](shape.cpp) inlines the actual helper, maps original globals
to private fixture bytes and uses checked read/write functions. It retains
all source operations, including the nine-byte clear, byte counter wrap and
shift-mask stores. The original native body and an observation clone run in
one KVM guest; BPF admission and JIT execution run in a separate KVM guest.
Python only orchestrates and reports. No product code or whole-image batch.

The 5,376 fixtures cover every single selected bit 0–255, empty/dense/sparse
bitmaps, word boundaries and runs of empty words, ignored symbol types,
shift/lock symbols, caps-shift remapping, and zero/nonzero initial counters
and shift state. A source-based model checks every read/write and final
source byte; native original and clone must also agree. Every returned BPF
entry checks the native event prefix and independently replays completed
source writes into the expected input image.

Both guests have four vCPUs/1 GiB and use Linux 7.1.8 #6, Ubuntu Clang/LLD
18.1.3, SHA256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
The image includes the approved generic typed-store/global-argument extensions;
verifier analyses and budgets are unchanged. LLVM/BPF is 18.1.3/v3, syscall
entry. This is private fixture execution, not a live keyboard or BusyBox run.

## Exact transformation for U

Source labels are assigned before cloning. The saved-value demotion is the
existing generic cut's demotion, retaining every cross-block scalar and PHI
in the same physical record. [selective-cut.h](selective-cut.h) differs only
in loop selection and the expected remaining-loop count: variant 1 selects
all natural loop backedges; variant 2 selects only top-level loop backedges.
There are exactly two nested source loops here. The raw `quantum` column
identifies variants; every entry calls the step once. This experiment selects the
known finite inner loop; it does not implement general finite-loop selection.

[local-values.h](local-values.h) applies the already measured local SSA
forwarding to **both** forms. It identifies incoming saved values separately
for each dispatch arm, loads them once on that arm, mirrors original stores
into temporary local cells and promotes those locals into SSA. The forwarding pass retains each form's physical spill stores. Source/reader/writer effects must be disjoint from the
compiler-private, exclusively owned record; that property is supplied by
these fixture functions, not by independent memory-safety verification alone.

**Prefix, once:** clear `shift_state`, clear all nine `shift_down` counters,
then load `key_maps[0]`. Save that sampled table pointer. No resume clears
counters or loads the table pointer again.

| Source loop | Both-cut control | Outer-only form |
|---|---|---|
| Selected key: `do_compute_shiftstate.bb.4 -> .bb.1` | Phase-1 pending return | Same phase-1 pending return |
| Empty bitmap word: `_find_next_bit.bb.4.i -> .bb.3.i` | Phase-2 pending return after a newly read zero word | Original ordinary backedge; no phase-2 entry or pending return |

**Outer cut:** finish the key's source operations, including any counter and
shift-state write. Copy word **24 -> 18** (selected shift accumulator) and
word **17 -> 19** (selected bit plus one), then set phase 1 and return pending
(0). These stores use the forwarded SSA values. Resume at `.bb.1` through
`reload.phase.1`, loading **6 / 18 / 19**: sampled table pointer, accumulator,
next key. Apply the original low-32-bit start conversion and begin the next
bitmap search. A selected bit 255 still suspends with next key 256; its
following entry exits without another bitmap read. No empty terminal entry
or source guard is removed.

**Inner loop's source bound:** `_find_next_bit` first checks `start < 256`.
Its initial word index is `start >> 6`, hence 0–3. Read and mask that initial
word at the original source point. On an empty word, `.bb.3.i` increments the
index and tests `index * 64 < 256` before `.bb.4.i` reads another word. A
zero new word takes the original backedge. The search therefore reads at
most four words and can reach index 4 only to exit without a fifth read.
No new counter, assumed range, unrolling or fixture-derived bound is added.
Local SSA forwarding preserves the index's within-entry value flow through
the real loop. The source predicates remain in the emitted program.

In variant 1, phase 2 resumes with **6 / 20 / 25**: sampled table, most
recently examined word index and enclosing shift accumulator. It advances
past that empty word without replaying it. In variant 2 these values remain
in SSA inside the same invocation; no return occurs at that edge. The next
nonzero word follows the original bit-count and key-symbol handling.

Both records remain **27 words / 216 bytes**, all eight-byte cells:

| Words | Saved values |
|---:|---|
| 0–3 | Unused; source takes no arguments |
| 4 / 5 | Phase / diagnostic completion, not a Linux return value |
| 6 | Sampled key-table pointer |
| 7–10 | Low-32-bit start, initial word index/masked word/base bit |
| 11–13 | Next word index/base bit/new word |
| 14–17 | Selected bit, raw symbol, new shift mask, next key index |
| 18 / 19 | Outer accumulator and next-key PHIs |
| 20 | Inner word-index PHI |
| 21–24 | Selected word base/nonzero word/helper result/selected accumulator |
| 25 / 26 | Existing cross-block reload spills for accumulator/helper result |

[saved-state.csv](saved-state.csv) gives the measured physical fields;
[incoming-cells.csv](incoming-cells.csv) gives every dispatch load. Fields
are not compacted. The fixture backs them with 256 words; the tail stays
zero. Source completion writes diagnostic result 0, marks done and returns
1: phase 3 in the both-cut form, phase 2 in the outer-only form. Pending
preserves the result sentinel. Already-done/invalid re-entry returns 1/2
unchanged. The external fixture guard fails rather than shortening a scan.

## Result

| Form | Admission | Processed instructions | BPF slots | JIT bytes | Pending returns |
|---|---|---:|---:|---:|---:|
| Original two loops | Refuses at 1,000,001 processed | 1,000,001 | — | — | — |
| Cut both loops, local SSA | Accepted | 1,963 | 393 | 1,913 | 69,168 |
| Cut only selected-key loop, local SSA | Accepted | 8,740 | 387 | 1,885 | 59,856 |

Both transformed steps and their read/write functions receive named
independent verification at the unchanged 1,000,000-instruction limit. The
outer-only form retains a real loop in its admitted function. Record size
stays 216 bytes and map size 55,328 bytes. Backend stack grows **16 -> 24
bytes**, total states **172 -> 812** and peak states **69 -> 105**.
IR record loads fall **7 -> 4**, stores **33 -> 32**: all 29 spill-store sites
remain, while phase-2 reloads and its pending phase store disappear.
[Accesses](record-accesses.csv), [all store sites](record-store-sites.csv),
[stack](stack.csv).

All **5,376 original native calls / 10,752 native-BPF comparisons pass**,
zero errors. Both forms preserve 544,780 ordered source accesses and 176,264
source writes, including exactly one clear and table sample per call.
The source model and native traces agree; every returned source image matches
an independent replay of native writes. Maximum pending stays 256. Exactly
**9,312 inner-loop suspensions disappear**; all 59,856 selected-key suspensions
remain.

There are **139,776 saved-record snapshots**. At every shared selected-key
suspension and source completion, **65,232 pairs** match across all 256 backing
words and four controls, normalizing only the different done-phase number.
The 9,312 inner-cut snapshots have no counterpart in the outer-only form.
Argument/control prefix and unused tail are checked directly; internal spill
values have pairwise comparison, not an independent native spill model.
No runtime timing was measured.

The initial native run completed, but the compiled run's verbose uncut log
filled the 240-second serial-transfer window. Its recovered partial controller
verdict and named logs do not replace a complete case/record report. The final
pair requests failure/statistics logging for the uncut form and has a
600-second transport window. All emitted native `.text` and BPF `.text`/`syscall`
sections are identical across attempts. Verifier limits never change.
[Code controls](code-control.csv), [attempts](attempts.csv).

## What it teaches

A nested source loop does not always need its own suspension point. Keeping
its index in SSA exposes the existing four-word bound to the verifier, so
one outer cut suffices for this caller. The cost is more work proving all
paths through that finite loop. Here 9,312 fewer re-entries and slightly
smaller code trade against 1,963 -> 8,740 processed instructions and eight
more stack bytes. Selective cutting is therefore a measured tradeoff, not a
default proof-cost improvement. General finite-loop selection is still open.

Live kernel compilation still needs typed key-table/bitmap pointers, the
source lock and object lifetimes, private-state effect inference and compiled
runtime re-entry. Fixture equivalence does not establish those properties.
No WK compilation/closure gain or run-time speed is inferred.

[Short analysis](analysis.md), [measurements](measurements.csv),
[boundaries](boundaries.csv), [native edges](native-edges.csv),
[record comparisons](record-audit.csv) and [attempts](attempts.csv) accompany
compressed raw `results/proto-keyboard-select-20261014-preflight/`,
`results/proto-keyboard-select-20261014-01/` (incomplete transfer) and
`results/proto-keyboard-select-20261014-02/` (complete pair).
Both selected workspaces are removed by the runner; no workstream `.build` tree is
created. Reproduce with `python3 experiments/proto/archive/loops/keyboard-selective-loop-cut/run.py --out results/<fresh-run>`,
then `python3 experiments/proto/archive/loops/keyboard-selective-loop-cut/extract.py --raw results/<fresh-run>`.
