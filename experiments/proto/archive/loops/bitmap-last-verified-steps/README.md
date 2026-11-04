# A standalone descending bitmap scan

## Question

Can the generic loop cut admit Linux `_find_last_bit` as its own global
function, retaining the unsigned 64-bit size, partial-word mask and exhaustion
result? WK lists it fifth in the next BusyBox closure layer: **846 overlapping
paths**, with an instruction-limit failure and own body `not_checked`.
This is a hypothetical rank assuming the top three blockers admit, not 846
new admissions. [priority.csv](priority.csv) preserves that distinction.

The earlier [descriptor-table prototype](../../../../../archive/experiments/proto/archive/loops/fdtable-size-verified-steps/README.md)
inlined two scans beneath a caller with a 32-bit count. It did not measure
this standalone interface. No carried-state encoding is changed here.

## Setup

Extract this one leaf from durable canonical LLVM IR. Reuse the retained WK
`025513Z` assembly and integer bit-scan passes and the existing C++
[generic backedge cut](../integer-parser-verified-steps/shape.cpp). Native
Linux runs separately in KVM, retaining its original BSR assembly; an
observation clone records every word index/value. An independent bit-by-bit
search checks both native answers. The second guest executes the BPF JIT and
compares every pending read prefix and completed trace, result and unchanged
input image. No native call handles a compiled entry.

The 696 cases cover sizes 0–65,536, every single bit through position 128
under three extents, word-boundary/high-position bits, empty and mixed maps,
all-ones maps, and partial final words whose stored padding bits are set.
There are ten zero-size cases, which read no word. These are finite private
inputs; the emitted source argument remains 64-bit and receives no source cap.
The checked private reader restricts access to its allocated fixture, without
claiming live Linux bitmap authority. No new KOperation or native registration.

## Result

| Calls per entry | Admission / processed instructions | BPF slots / JIT bytes | Comparisons / pending returns |
|---:|---|---|---|
| Uncut | rejected; 1,000,001 | unrun | unrun |
| 1 | admitted; 841 | 173 / 847 | 696 / 19,793 |
| 16 | admitted; 910 | 236 / 1,132 | 696 / 1,054 |

Both accepted forms have an independent named `bitmap_step` check; the
sixteen-call group also verifies independently. The limit remains 1,000,000.
All **1,392 compiled comparisons and 40,958 ordered word reads** match the
separate native code, with zero result, prefix, input, access, pending-result,
re-entry or test-run errors. Read indices descend exactly once per word.
Maximum pending returns fall from 1,023 to 63 with grouping. Complete and
invalid-phase re-entry preserve the whole record/input/trace image.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM 18.1.3/BPF `v3`, four-vCPU/1-GiB KVM. This dirty image differs from
pristine upstream and WK's current L1 image; verifier/JIT/limits are unchanged.
Fixture admission supplies no whole-image or BusyBox closure gain.

## Exact compiler shape for U

There is one source loop. Cut only the taken edge from `_find_last_bit.bb.4`
(original block `21`) to `bb.2` (original block `10`). Its masked word is
already known to be zero. The source decrements the index, sets the next mask
to all ones, and tests the **old** index for zero. The zero-index exhaustion
edge remains a normal return of the original size. Only its nonzero edge
saves the new index/mask, selects phase 1 and returns pending.

Phase 1 dispatches directly to `bb.2` to read and mask the next lower word.
It does not recalculate `(size-1)/64`, reapply the first partial-word mask or
reread the prior word. A nonzero masked word retains the source highest-set-bit
calculation and return. Zero size retains the original zero/no-read exit.

The unchanged full-width record has **19 cells/152 bytes**, with thirteen
cross-block spills. The C++ rule demotes PHIs/cross-block values, demotes
cross-block loads introduced by that operation, and moves those slots into
the record; incoming stores execute before the pending return.

| Cells | Saved value |
|---|---|
| 0 / 1 | Bitmap address / original 64-bit size |
| 2–3 / 4 / 5 | Unused wrapper cells / phase / completed result |
| 6–9 | Captured bitmap address, captured size, first-word mask, initial last-word index |
| 10–12 | Masked word, successful bit-position result, decremented index |
| 13–14 | Incoming loop mask and index |
| 15–16 | Successful word's index and masked value |
| 17–18 | Return-join value, re-spilled current index |

Phase 0 captures and initializes; 1 resumes the word header; 2 is complete.
Pending returns 0 and preserves the result sentinel; completion stores the
source result and phase 2, then returns 1; NULL/invalid phase returns 2.
Sixteen finite ordinary calls group steps without bounding source work.

## What it teaches

The descending scan needs the same generic cut as forward bitmap searches,
but its saved index/mask and exhaustion condition differ. Treat the final
partial-word mask as initialization and change it to all ones on a taken
backedge. Preserve the original extent as the empty-map answer. An off-by-one
cut could duplicate the old word, skip index zero or mistake padding for a
valid bit; ordered traces and boundary cases check those failures together.
Live bitmap lifetime and the compiled re-entry runtime remain open. No
timing, product compiler change or complete-kernel execution is claimed.

The first two attempts stop in host setup. The third completes native KVM
but refuses the first returning load in the private reader, whose guard lost
the checked-index relationship. The fourth keeps the checked index as the
map-address operand with the existing empty compiler identity barrier.
All range/alignment checks stay visible; source/cut/state are unchanged.
Its native object/controller/image match the third, whose oracle is reused.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native observations](native.csv), [boundaries](boundaries.csv), [coverage](coverage.csv),
[attempts](attempts.csv). Compressed raw: `results/proto-bitmap-last-20261013-01/`
through `-04/`.

```sh
python3 experiments/proto/archive/loops/bitmap-last-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/bitmap-last-verified-steps/extract.py --raw results/<completed-run> --failed results/<first-attempt> results/<second-attempt> results/<third-attempt>
```
