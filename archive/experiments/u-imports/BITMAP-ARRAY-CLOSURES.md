# Original mixed-width bitmap conversion closures

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Complete source bodies `bitmap_from_arr32`, `bitmap_to_arr32` and repeated
`__bitmap_complement` compile, pass stock admission together and execute as BPF.
Separate four-vCPU native/BPF KVM guests match **1,024 paired cases, zero
differences**. A fresh canonical-image load admits the exact same object.
There is no external native source implementation, function substitution,
new kernel service, verifier change or budget increase.

| Same complete three-body pilot | Original narrow index | Widened rounded count |
| --- | ---: | ---: |
| Compiled | 3 | 3 |
| Stock admitted | 0 | 3 |
| Running as BPF | 0 | 3 |
| Paired cases | 0 | 1,024 |
| Differences | Unmeasured | 0 |

Only the two conversions are new: completed scoped U contributions move
**49→51 compiled/admitted/running**, private write bodies **45→47**, plus
four numeric reference-counter bodies. U includes two earlier inlined queue
body diagnostics, excluded by M2. M2 last published **70/21,462** (`020c7887`);
these two newly loaded source functions await its evidence join. No new traced
execution, complete subsystem, switching or all-eBPF boot result is inferred.

The C++ LLVM module pass `ebpfos-rounded-indices` recognizes a zero extension
of `q-1` or `(q-1)>>s`, where `q=(n+2^k-1)>>k`, `0<k<w`, and `0<=s<w`.
It requires a noundef scalar argument, a local definition whose every use is
an exact direct call, LLVM KnownBits maxima at **every** caller excluding
rounding overflow, and a dominating source nonzero branch on `n` or `n&mask`.
Escapes, public/unknown callers, potential wrap and unguarded forms stay
unchanged. No source/function-name rule, presumed range attribute or added
runtime guard is used.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-bitmap-array-closures-20261007`, [results/u-bitmap-array-closures-20261007.tar.gz (record)](../../history/data/u-bitmap-array-closures-20261007.tar.gz.md).

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#bitmap-array-closures).
