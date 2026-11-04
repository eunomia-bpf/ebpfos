# Integer-union source closures, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

`can_vma_merge_left` and `can_vma_merge_right`, real functions in the
1,012-root `2d3e88d9f` BusyBox cohort, both compile with their complete source
closures, pass the stock verifier and run in four-vCPU KVM. A separate
native guest executes their original Linux source bodies on the same
fixtures: **2,048 paired cases / zero differences**.

| Root (`mm/vma.c`) | Complete source closure | Cases | True results | Admitted | Running |
| --- | --- | ---: | ---: | ---: | ---: |
| `can_vma_merge_left` | root + `is_mergeable_anon_vma` | 1,024 | 12 | 1 | 1 |
| `can_vma_merge_right` | root + `is_mergeable_anon_vma` | 1,024 | 12 | 1 | 1 |

The source reads `vm_area_struct`'s flag union and
`vma_merge_struct`'s `vm_flags`/`vma_flags` union through the typed flag-struct
view. Both occupy the same 64-bit storage in the source BTF. The fixture
writes `merge.vm_flags` through the integer alternative, then the original
Linux bodies read it through `vma_flags`. Their flag difference and mask
operations must preserve the underlying bits, including high bits.

The fixture varies zero versus high-bit base patterns and eight differences:
equal flags, the ignored 2,048 bit, write/shared bits, bits 63 and 47, all
bits, and a combination of ignored and significant bits. These storage
patterns test integer semantics; they do not assert that every pattern is a
legal live MM configuration. Other dimensions are absent/present target,
adjacency, file identity, page offset, nullable anon identity and
empty/singleton lists. Both positive and negative outcomes occur.

The right-side fixture uses `can_merge_left=false`, so the additional
cross-VMA anon compatibility branch is outside coverage. Middle and
copied-from VMAs are absent. There is no pointer-union alternative, tagged
pointer, concurrent mutation or bitfield update in this proof subset.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/v-union-closures-repeat`, [results/v-union-retained-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-union-retained-2d3e88d-20261007.tar.gz.md), [results/v-list-closure-regression-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-list-closure-regression-2d3e88d-20261007.tar.gz.md), [results/v-union-canonical-admission-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-union-canonical-admission-2d3e88d-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-unions).
