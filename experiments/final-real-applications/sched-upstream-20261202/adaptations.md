# v7.2 fair.c adaptations to frozen Native headers

Coordinator continuation authorizes the v7.2 fair.c logic with frozen 7.1.8 headers, retaining rq, dl_rq, cfs_rq and sched_entity exactly. No header, kernel, image, verifier or Native change is included. The complete fair.c is proposed, including unchanged definitions. Every change relative to v7.2 is in adaptations.patch; upstream-fair.patch is the complete proposal relative to frozen fair.c.

There are 11 changed or inserted statements/declarations/initializers, counted separately below. Comments are not statements. File for every row is kernel/sched/fair.c; line numbers refer to the projected proposal, not to the patch file. The two original active sd_balance_shared sites are v7.2 lines 8427 and 8436; the third is line 14014 in the NO_HZ code. The pick_task declaration/predicate are v7.2 lines 9914/9947. The wrapper is inserted immediately before v7.2 fair_server_pick_task; its operations-table entry restores the image's existing slot.

| Proposal line | Adapted statement or declaration | Reason |
|---|---|---|
| 8427 | `sds = rcu_dereference_all(per_cpu(sd_llc_shared, cpu));` | Use the frozen per-CPU LLC shared-domain object; sd_balance_shared does not exist in the image. |
| 8436 | `sds = rcu_dereference_all(per_cpu(sd_llc_shared, cpu));` | Use the frozen per-CPU LLC shared-domain object; sd_balance_shared does not exist in the image. |
| 9914 | `static struct task_struct *pick_task_fair(struct rq *rq, struct rq_flags *rf)` | Keep the frozen TU-local selector linkage; the Native fast-path entry remains pick_next_task_fair. |
| 9947 | `if (!rf || sched_core_enabled(rq))` | The frozen pick_task/fair-server contract permits a null rq_flags pointer; its idle return must not enter rq_unpin_lock with that pointer. |
| 9960 | `pick_next_task_fair(struct rq *rq, struct task_struct *prev, struct rq_flags *rf)` | Retain the frozen three-argument Native scheduler entry and operations-table ABI. |
| 9962 | `struct task_struct *p = pick_task_fair(rq, rf);` | Select with the v7.2 implementation inside the frozen pick-next interface. |
| 9964 | `if (p && p != RETRY_TASK)` | Preserve null and RETRY_TASK results before previous/next accounting. |
| 9965 | `put_prev_set_next_task(rq, prev, p);` | Perform the accounting required by the frozen pick_next_task_fair caller; CONFIG_FAIR_GROUP_SCHED is absent in this image. |
| 9966 | `return p;` | Return the selected task or the unchanged null/RETRY_TASK sentinel to the frozen caller. |
| 14025 | `sds = rcu_dereference_all(per_cpu(sd_llc_shared, cpu));` | Use the frozen per-CPU LLC shared-domain object; sd_balance_shared does not exist in the image. |
| 15377 | `.pick_next_task		= pick_next_task_fair,` | Fill the existing frozen operations-table slot. |

Host syntax-only compilation of unadapted v7.2 fair.c returned 1 with 88 errors and 4 warnings; the errors expand from the two active missing sd_balance_shared references. With the listed adaptations it returned 0. Commands and diagnostics remain under /workspaces/store/trees/edit-loop-native/raw/sched-upstream/adaptation/. The failed initial source-adaptation script assertion changed no proposal file; it counted two sd_balance_shared sites, while the source has three including NO_HZ. The subsequent proposal includes all three.

component.py invokes tools/eval/composition/source.py, using the retained patch and frozen kernel/sched/.fair.o.cmd. config.json lists 614 definition names from both fair translation units and the existing source inventory; this is a requested-name list, not an emitted-definition count. The host live-entry selection retains 65 non-init Native targets. Inlined definitions stay part of their compiled caller/provider closure; they are not published as unreachable targets. The producer's emitted definitions, entries, operations tables and tiers are pending. Its package is checked again by live_entries.py after packaging.

Host producer --dry-run returned 0 (guest false). No guest, correctness run or timing cohort has run for this continuation. Correctness publication/restoration, untimed PostgreSQL/Redis/nginx checks, serial state, one scoped service selection, and the single four-window cohort follow component production. Runtime compat isolation and verifier results will be reported from the actual package/loader records; no static-verification claim follows from these host checks.
