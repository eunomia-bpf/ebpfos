# Bitmap popcount verification boundary

**Question.** Does outlining the two population-count operations in the real
`__bitmap_weight` body reduce stock verifier work, and does that admit its
unrestricted word loop?

**Setup.** One saved WK body, unchanged word-loop edges and partial-word mask,
LLVM 18.1.3/BPF v3. Eight controls compare inline operations with one static
or global scalar helper, and unrestricted global roots with caller-bounded
static roots. Canonical stock Linux 7.1.8 #10 runs in four-vCPU KVM. Separate
native builds of the selected original and outlined LLVM bodies run against
a per-bit oracle. No whole-image batch runs.

**Result.** All three unrestricted global roots reach 1,000,001 processed
instructions. With a 0–4,096-bit caller range, inline/global-helper/static-helper
work is 1,936/907/2,203 instructions, with 23/20/32 total and peak states;
all three admit. Root plus outlined helper falls from 92 to 72 BPF slots;
root stack falls from 24 to 16 bytes. All 8,192 native cases agree. The initial
helper had an unnamed BTF parameter: five loads discarded BTF and failed at
a scalar memory read. Naming it repaired metadata with identical root/helper
instruction bytes; those failures are retained separately.

**What it teaches.** A scalar arithmetic operation can be a useful independent
verification boundary once the loop extent is known. Static outlining can
increase verification work despite smaller emitted code. Neither form solves
the unrestricted source loop; the diagnostic caller range is no all-caller
proof. This supplies no WK admission credit or BPF execution result.

[Analysis](analysis.md), [admission](admission.csv),
[native comparisons](native-cases.csv), [native summary](native-summary.csv),
[named checks](named-checks.csv), [shapes](shape.csv), [BTF](btf.csv),
[initial loads](initial-loads.csv), [BTF repair](btf-metadata.csv),
[unchanged code](metadata-code.csv), [host attempts](host-attempts.csv),
[guests](guests.csv), [selected WK row](selected-wk.csv).
Raw: `results/proto-bitmap-popcount-boundary-20261011/` (compressed).
The existing [repeated-proof lesson](../../../../../archive/lessons/px2-repeated-loop-proof-work.md)
and [unnamed-parameter lesson](../../../../../archive/lessons/unnamed-btf-function-parameters.md)
are updated.

```sh
python3 experiments/proto/archive/loops/bitmap-popcount-boundary/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/bitmap-popcount-boundary/extract.py --raw results/<fresh-run>
```

A fresh run reproduces the corrected eight-load matrix and native comparisons;
the additional initial/correction tables describe the retained original campaign.
The selected WK cache, frozen proof driver and canonical image named in `run.py`
must remain available. C++ performs LLVM transformations, loading and native
execution; Python only orchestrates and extracts reports.
