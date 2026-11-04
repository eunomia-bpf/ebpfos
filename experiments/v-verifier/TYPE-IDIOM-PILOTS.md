# Type idiom designs and first pilots, 2026-10-06

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The [second pilot step](LIST-PREDICATE-PILOTS.md) subsequently proves two
native-list predicates in place and exercises the bitfield reader. Counts
below are the retained first-step results.

Design step `4d4a6c11` writes the six [type idiom designs](../../docs/idioms/README.md).
Broad error-message retries are stopped. An unverified scalar-union draft was
reverted, its two untracked fixtures removed, and the old owned 6531 build
retired. No product compiler, kernel source or verifier change is landed in
this step. Existing C++/LLVM lowering supplies the first proven subset.

| Idiom | Design written | Real current-cohort pilots | Built | Stock admitted | Running | Result |
| --- | --- | --- | ---: | ---: | ---: | --- |
| Per-CPU | Yes | `irq_fpu_usable`, `rcu_is_cpu_rrupt_from_idle` | 2 | 2 | 2 | Named current-CPU reads pass |
| Lists/container-of | Yes | `pid_delete_dentry`, `insert_vmap_area`, `reusable_anon_vma` | 3 | 1 | 0 | Unproven; list predicate admitted only |
| RCU pointers | Yes | `__get_file_rcu`, `__legitimize_mnt` | 2 | 0 | 0 | Unproven; pointer/reference and scope contracts remain |
| User copies | Yes | `memdup_user`, `strndup_user` | 0 | 0 | 0 | Unproven; nonstruct pointer-result entry contract missing |
| Tagged pointers | Yes | `next_uptodate_folio`, `shmem_get_folio_gfp` | 1 | 0 | 0 | Unproven; pointer bitwise operation / missing native BTF FUNC |
| Unions/bitfields | Yes | `free_vmap_area_rb_augment_cb_rotate`, `free_tail_page_prepare`, `tracefs_d_revalidate` | 3 | 1 | 0 | Unproven; bitfield reader admitted but unbound |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-type-idiom-pilots-2d3e88d-20261006.tar.gz](../../results/v-type-idiom-pilots-2d3e88d-20261006.tar.gz), [results/v-aborted-union-scalar-design-switch-20261006.tar.gz](../../results/v-aborted-union-scalar-design-switch-20261006.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-idiom-pilots).
