# Constant pointer selects in diagnostic caller layouts

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The matching 993-function BusyBox set has **221 compiled / 69 stock-verifier
admitted functions**. The same-IR pair is **221/68 → 221/69 (+0 compiled,
+1 admitted)**, adding `is_mergeable_anon_vma` with no lost admissions.
These are synthetic-entry load admissions, not compiled BusyBox execution
or native object bindings; `D_L` is unchanged.

| Arm | Compiled / 993 | Stock admitted / 993 |
| --- | ---: | ---: |
| Previous graph analysis | 221 | 68 |
| Constant pointer selects | 221 | 69 |
| Rule's change | 0 | +1 |

The preceding set has 43 pointer-type and 38 invalid-access first failures.
Most larger preflight and external-BTF classes require separate import work.
This step addresses a generic caller-layout gap within the memory failures.
The graph already propagates actual constant integer caller arguments into
direct callees. It now uses that context to resolve pointer selects while
discovering roots and constant offsets for loads, stores, memory intrinsics
and direct-call arguments. An unknown condition selects neither arm, and
unsupported layouts keep their existing fallback.

The original pointer select, memory operations and source function bodies
remain intact. The analysis constructs only the diagnostic caller. Scalar
bytes remain unknown map inputs; typed pointers remain checked lookups and
stack spills. Existing map-key and stack allowances are unchanged, and the
stock verifier still checks the emitted program.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/s-busybox-pointer-select-20261003/`, `results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#pointer-select-context).
