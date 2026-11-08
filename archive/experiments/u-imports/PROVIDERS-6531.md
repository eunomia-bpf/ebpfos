# Admitted providers on the 6531 pin

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ splitter now resolves direct calls through non-interposable LLVM
aliases, including alias chains, before deciding native imports or admitted
providers. Closure mode retains their bodies. The cut regression covers all
three choices and passes with LLVM 18.1.3. The canonical input contains eight
aliases but no calls through them, so this rule itself contributes no gain
to this cohort.

Using the existing admitted-provider binding on the matching 1,006-function
BusyBox cohort gives:

| Measure | Matched U control | Provider round | Change |
|---|---:|---:|---:|
| Compiled | 790 | 791 | +1 |
| Stock-verifier admitted and bound | 22 | 24 | +2 |
| Clean exercised functions | 20 | 21 | +1 |
| Native permission first failures | 234 | 234 | 0 |
| Container-offset first failures | 120 | 120 | 0 |
| Distinct-kfunc limit first failures | 18 | 18 | 0 |
| KOperation permission first failures | 3 | 3 | 0 |

`can_vma_merge_left` and `can_vma_merge_right` both move past load and run
(30 and 18 compiled calls respectively). No admission is lost. Their shared
`is_mergeable_anon_vma` body runs inside the composed providers; its separate
entry is uncalled, explaining the net exercised gain of one. `kernfs_active`
and `tracefs_d_revalidate` also remain uncalled.

The permission total is unchanged because newly compiled `current_time`
stops at `ktime_get_coarse_real_ts64_mg`, and `proc_pid_lookup` now stops at
`find_task_by_pid_ns` after its previous argument diagnostic. The splitter
also includes concurrent lane I native ABI fallback changes (02945347 and
6e83f223); the compiled gain is not attributed to the alias rule alone.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-providers-6531-20261006.tar.gz](../../results/u-providers-6531-20261006.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#providers-6531).
