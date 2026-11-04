# Opaque leaves in diagnostic caller graphs

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The matching 993-function BusyBox set has **221 BPF compiled / 74
stock-verifier admitted functions** in this measured configuration. The
same-IR pair is **221/73 → 221/74 (+0 compiled / +1 admitted)**, adding
`can_vma_merge_right` with identical compiled IDs and no lost admissions.
All six real four-vCPU KVM guests complete their loader census. These are
synthetic-entry admissions, not compiled BusyBox execution or native object
bindings; `D_L` is unchanged.

| Paired arm | Compiled / 993 | Stock admitted / 993 |
| --- | ---: | ---: |
| Existing graph construction | 221 | 73 |
| Opaque-leaf fallback | 221 | 74 |
| This rule | 0 | +1 |

Pointer type and memory-access failures are the largest independently
movable verifier classes in this pipeline: the control has 40 pointer-type
and 36 invalid-access first failures. Larger unmapped-form and external-BTF
classes require separate import work. Existing graphs allocate a checked
child pointer for every loaded pointer field, including leaves whose
contents have no inferred accesses. Opaque leaves consume keys even when
the source only compares their bits. A complete graph can therefore exceed
the existing key or caller-stack allowance and fall back to an incomplete
shallow layout.

The root pass preserves every graph that already fits. If construction
fails or exceeds the existing stack allowance, it retries while omitting
child maps for leaves with zero inferred extent and no child fields. Their
bits stay unknown in copied map data; accessed children retain typed
lookups and stack spills. A temporary leaf can be inspected at the object
limit and discarded before assigning a map key. Real key exhaustion,
unknown extents and oversized typed objects still fall back. This neither
raises verifier budgets nor changes source function bodies or branches.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/s-busybox-opaque-leaves-20261003/`, `results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`, `results/s-busybox-partial-context-20261003/`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#opaque-leaf-fallback).
