# M3 field declaration inputs (2026-10-04)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

`field_declaration.py` joins M3's field-level `field-ownership.tsv`, its
versioned manifest and the matching image's raw BTF. It emits **3,325**
syscall-program scalar field candidates
with the component, exact BTF type ID and layout version, field name, byte
offset, byte size and writer source. It omits ambiguous field owners,
pointer or aggregate fields, bitfields, duplicate names, mismatched offsets,
and fields without one writer source. The exact-image table and generation
output are in `results/u-owned-fields-20261004/`. Its exclusion test passed.

The earlier whole-struct filter produced 2,490 rows. M3's field-level table
adds 884 rows and removes 49 that its
exact field evidence does not support. The `hrtimer_cpu_base.expires_next`
candidate remains at BTF ID 36527, offset 24, size 8. The generated rows
are declaration **inputs**, not a grant: M3 labels single-source matches as
candidates and cannot prove exclusive ownership, aliasing or lifetime.

`program_fields.py` now projects those rows onto compiled cut functions by
an exact writer-function and source match. It excludes a function if its
candidate fields name more than one component. On the committed M3 snapshot
and frozen cut cohort, it emits **315 field rows for 140 compiled programs**;
**14** multi-component programs are excluded, and **26** of the 140 programs
already pass the stock verifier for unrelated reasons. The `hrtimer_reprogram`
row maps to program 6355 and the same `expires_next` BTF layout. Raw inputs
and output: `results/u-owned-fields-20261004/`.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-owned-fields-20261004/`, `results/u-field-hook-20261005/verifier-build.log`, `results/u-program-fields-20261005/`, `results/u-global-data-probe-20261004/full891/`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#field-declarations).
