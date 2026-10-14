# SC ops-table addresses

| Group / rule | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| Native addresses retained in ops initializers; bind address-only equality uses to the original allocated VAR | 10 executed bodies | 0; 3 newly compile, 4 clear the initializer barrier | 23 C++ and 106 existing native control groups pass; three scoped KVM loads refuse; no entry execution or execution differential |

| Next barrier | Bodies |
|---|---:|
| Native initializer still used as data, stored address or ordered comparison | 6 |
| Unresolved indirect targets (`set_task_cpu`) | 1 |
| Missing extern BTF (`stashed_dentry_prune`, `enqueue_task_rt`) | 2 |
| Per-CPU pointer plus scalar with unbounded minimum | 1 |

[CSV](native-global-identities-20261014.csv) names all ten bodies. New objects:
`attach_recursive_mnt`, `post_init_entity_util_avg`, `update_other_load_avgs`.
The containing layout is checked; callback pointees are neither accessed nor
called. Initializers remain metadata evidence. Call-target and verifier checks
remain unchanged. The scheduler VAR resolves before its later load rejection.

Largest greedy executed groups remain dentry callbacks (17 bodies, 13 executed)
and scheduler callbacks (29, 10), blocked by unknown writes. All 942 bodies
supply zero new finite-immutable matches; that candidate is withheld. Saved
M2/WK reach for the ten-body group overlaps 841 BusyBox / 1,581 CORE / 14,944
image-body roots; these are source reaches, not predicted gains.

LLVM 18.1.3, frozen `bd50987d7b37` plus this rule; image `2922b6f3174a`, BTF
`1e8a7570b1a3`, four CPUs / 4,096 MiB, unchanged budgets. Raw commands, failed
controls, outputs and KVM triplets: `results/sc-native-global-identities-20261014/`.
WK's latest compiler losses belong to U; no SC regression is reported. Full
admission and closure acceptance remain WK's next run.
