# Original bitmap-shift closures: coupled bounds and clearing

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Complete original `__bitmap_shift_left`, `__bitmap_shift_right` and
`__bitmap_complement` source bodies compile, pass stock admission together
and run as BPF in the existing private-buffer fixture. Separate four-vCPU
native/BPF KVM guests agree on **1,024 paired cases, zero differences**.
No external native source implementation or function substitution is used.

| Same three-function pilot | Previous clearing prototype | Coupled-bound form, indices preserved |
| --- | ---: | ---: |
| Compiled | 3 | 3 |
| Stock admitted | 0 | 3 |
| Running as BPF | 0 | 3 |
| Paired cases | 0 | 1,024 |
| Differences | Unmeasured | 0 |

Completed U contributions move **46→49 compiled/admitted/running**; scoped
write bodies **42→45** plus four numeric reference-counter bodies. The U
aggregate includes two earlier inlined queue-body diagnostics, which M2
excludes from its headline. These three new source functions survive as
loaded BTF functions. M2 last published **67/21,462** (`79ce14ae`); this result
supplies three new closure-complete admissions for its next evidence join,
not a completed subsystem or boot result. No new traced-execution credit is
inferred from this private fixture.

`tools/componentizer/idioms/coupled_bounds.cpp` normalizes a guarded distance
loop's exit. The IR must contain, on the same header/backedge:

- A counter starting at zero and advancing by one.
- An absolute index starting at `zext(start)` and advancing by one.
- An equality/inequality comparing the next counter to `zext(end-start)`.
- A dominating unsigned condition establishing `start < end`; invariant
  integer bounds with defined or frozen leaves; matching widths; and an
  existing next index dominating the comparison.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-coupled-bounds-20261007`, [results/u-coupled-bounds-20261007.tar.gz (record)](../../history/data/u-coupled-bounds-20261007.tar.gz.md).

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#bitmap-shift-bounds).
