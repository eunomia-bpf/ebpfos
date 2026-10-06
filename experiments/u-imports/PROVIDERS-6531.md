# Admitted providers on the 6531 pin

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

Sixty-three edges bind admitted compiled bodies. Static native candidate
edges fall from 43,025 to 42,972: 55 roots decrease and four increase after
providers expose dependencies. These are static counts; dynamic native-call
`D_L` remains unmeasured. Providers are statically linked bodies, and the
combined importers are admitted again by the stock verifier.

## Execution and limits

The round rebuilds the 59 affected roots, retains 947 matching-image outcomes,
loads all 791 resulting objects, and substitutes all 24 admissions together
in one composed KVM run. Each guest uses four vCPUs and 2 GiB under the shared
KVM lock. Kernel pin 6531fb1b5 and the control's actual native image/BTF remain
the same. The workload makes 2,148 compiled calls with zero fallbacks, equal
native-control BusyBox stdout and no first divergence. No kernel or verifier
limit changes are included.

An initial diagnostic trial passed raw linker names instead of the existing
C++ native identity table. Fourteen extern failures then masked later
diagnostics, including thirteen call-limit failures. That trial is retained
under `trial-raw-linker-names/` and excluded from the comparison. Corrected
input restores all eighteen call-limit failures and has no extern barrier.

The final alias inventory refactor was host-tested after extraction; with
no canonical alias calls or chains, it changes no executed alias path. Raw
compiler/image identities, build tables, every load verdict, composed logs
and the regression output are in
`results/u-providers-6531-20261006.tar.gz`. IR and images stay under `.build`.
The active generated COMMON set remains 253 IDs within the unchanged 256
bound. The newly generated `get_symbol_offset` ID is absent from that image
and is not a first failure; full native import coverage is not claimed.

Next: supply the missing mutation, context and pointer lifetime contracts
for denied imports, and measure container writes after the import barrier.
