# Mixed-width bitmap closure join — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**72/21,462 configured-image functions confirmed closure-complete (0.3355%).**
U `fb0ab0cc` adds two original source bodies, `bitmap_from_arr32` and
`bitmap_to_arr32`, with the repeated `__bitmap_complement` in one linked
private-buffer program. Successful selections **36→37**, paired cases
**65,600→66,624**, zero differences. Complete subsystem admissions and
concurrent KVM switches remain **0/0**; all-eBPF boot is untested.

M2 freshly loads the exact producer object in the saved canonical four-vCPU
KVM. Loaded BTF contains the driver and all three source bodies; source/final
closure reachability joins with no external native implementation. Stock
verifier statistics, unchanged budget:

Object SHA256:
`952d31f886bddb794bd8076637e1d5f98a3f01e1f8b83247ffe570c5dbedaaac`.
LLVM18.1.3. Canonical source/admission image `2d3e88d9f` SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Separate native/BPF producer guests use image `e5604910b`, SHA256
`171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca`;
stock verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
The producer reports four JIT subprograms / 2,036 bytes.

The two conversion orders each have 512 cases. The independent
[numeric review](bitmap_array_state_review.py) checks all 34 recorded words
per case using integer prefix replacement, including intermediate and final
results, unchanged destination elements, original source buffers and all
192 final buffer/guard bytes. Lengths cover every value 0–256 bits; the
nonzero destination sentinels make untouched tails observable. All 1,024
native/BPF case records match, with zero numeric discrepancies. These are
archived paired execution results; this join's new execution is canonical
stock admission. No unexecuted differential run is claimed.

The producer's generic C++ LLVM rounded-index rule widens a positive rounded
count before subtracting one. For shifted tails it uses
`floor((q-1)/2^s) = ceil(q/2^s)-1`. Actual caller KnownBits bounds exclude
rounding overflow at every private direct caller; an existing source nonzero
branch dominates the site. Numerical indices, loads/stores and branches
remain unchanged. There is no new guard, source bound, buffer enlargement,
function substitution or verifier modification. Default loop strength
reduction stays enabled. See [the producer's rule and limits](../u-imports/BITMAP-ARRAY-CLOSURES.md).

Two composed program variants remain rejected, **16→18 load-control rows**:

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-bitmap-array-closures-20261007.tar.gz (record)](../../archive/history/data/u-bitmap-array-closures-20261007.tar.gz.md), [results/m2-bitmap-arrays-round-20261007.tar.gz](../../results/m2-bitmap-arrays-round-20261007.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#bitmap-arrays).
