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

## Producer job 3405 and application runner

Code commit 8384aa133ac37cf9fcb134494255902037d305e2, job 3405, trial 1796205028378336724. source.py completed with 64 entries and a forward zero-fuzz patch application. The job returned 1 afterward because component.py tried package/entries.json; the producer's authoritative metadata is bound/entries.json. The follow-up reads that file and copies the existing runner's entry metadata beside the package without recompiling. The initial worker log, producer.log, objects and queue receipt remain.

The package operations.tsv has zero rows. Native fair_sched_class and its frozen layout remain the operations table; its method text entries are replaced. One of the 65 requested targets, __sched_balance_update_blocked_averages, has no separate prepared program. Its source definition is identical in frozen and proposed fair.c; both corresponding caller definitions are included in the proposed translation unit. The exact emitted target list is retained in bound/entries.json. A final live-entry check and actual loaded tier counts follow; auto in the producer metadata is not a verifier result.

applications.py reuses ext4_together.py's file assembly, application setup, snapshot-backed disk and four-window implementation. Its correctness phase omits timed clients and instead runs 20 PostgreSQL count checks, 20 HTTP body comparisons and 20 Redis SET/GET pairs concurrently before publication, during machine-wide publication and after restoration, with pg_amcheck after each group. It saves full serial output and image-link counts. If those checks complete with zero client errors and zero WARNING/BUG/Oops lines, nginx is the service selected for the scoped window. The formal cohort uses the existing 5-second warmup and 40-second measurements, 4 vCPUs, 2048 MiB and CPUs 0–3; each window retains all original metrics. No formal cohort has been submitted.


Host metadata follow-up: bb4f01808b read bound/entries.json and completed the 62-text-target live check, then its summary used an absent function key and returned 1. The correction reads target instead. The subsequent metadata command returned 0: 64 entries, 62 text targets, 0 operation rows, 64 requested auto tiers, 0 live-entry refusals; separate requested target __sched_balance_update_blocked_averages is absent as recorded above. Package object bytes total 2795040. No code or component recompilation was used by these metadata reads.

The first application prepare-only command stopped because the canonical application bundle has no psql binary. The correctness runner now uses the existing pgbench binary with four clients, four threads and five transactions each, running a SQL query that returns a division-by-zero error when the pgbench_accounts row count differs from 100000. This remains 20 finite SQL correctness transactions per phase, with no duration-based load or rate-based service choice. Its original stdout is retained, including any timing fields the client emits. The following correctness host dry run returned 0: guest false, shell_rc 0, 1534 files and live_entries 0. No guest ran during either host preparation.


## Correctness job 3406

Commit bab37d8a90917faf1d8ae6580b9fd0bf0e89042d; trial 1796205772677788062; raw /workspaces/store/trees/edit-loop-native/raw/sched-upstream/correctness. Job return code 1, guest launch rc 0, loader rc 1. Image-link returned -22 before publication_attempted: linked/restored entries 0/0, operations 0/0, loaded verified/trusted 0/0, publication/restoration error fields 0/0. The before and post-loader-exit client groups each recorded PostgreSQL 20/0, HTTP 20/0, Redis 40/0 (completed/errors); all client rc and both pg_amcheck rc were 0. The global client group did not execute. Full serial WARNING/BUG/Oops matches: 0. The result file records these facts; no component execution is claimed.

The scheduler package has an empty operations.tsv. The reused ext4_together.live_package function writes a final newline even for an empty table; the guest mapping therefore sent one blank operations row. image_link.c read_operations rejects a row lacking fields with -EINVAL. The scheduler wrapper now keeps an empty operations table at zero bytes. The original ext4 runner, loader, verifier and kernel remain unchanged. The next correctness run uses a new correctness-2 output directory, preserving job 3406. No formal cohort has run.


## Correctness job 3407: recorded checks

Code 5d358f6185d003b8c4e1c6e822cd9905518095ad; job 3407; trial 1796206037745949892; raw /workspaces/store/trees/edit-loop-native/raw/sched-upstream/correctness-2. Queue receipt return code 0, guest launch 0, loader 0. Published/restored entries 62/62, operations 0/0, publication/restoration errors 0/0, refused 0, pipeline_bugs 0. Actual loaded tier: verified 0, trusted 64. The receipt's separate function_counts says verified 64/trusted 0; it is not the runtime loaded tier. Trusted/compat execution provides isolation and does not establish static verification.

| Correctness phase | PostgreSQL completed/errors | HTTP completed/errors | Redis completed/errors | pg_amcheck rc | Client rc (PG/HTTP/Redis) |
|---|---:|---:|---:|---:|---|
| before publication | 20/0 | 20/0 | 40/0 | 0 | 0/0/0 |
| published machine-wide | 20/0 | 20/0 | 40/0 | 0 | 0/0/0 |
| restored | 20/0 | 20/0 | 40/0 | 0 | 0/0/0 |

The complete serial log has 0 WARNING/BUG/Oops matches. The package's 62 text targets were accepted by live_entries.py with 0 refusals. nginx is selected for the scoped window from its completed body checks, without a rate/latency-based choice. The measured publication control interval is 35217197914 ns; final detach is 476460 ns. They are loader control intervals, not application pause measurements. Raw stdout also retains program_id_lookup results: 62 return 0 and the two non-text-only programs return -2 after detach; no retirement claim is made.

The single formal cohort command is python3 experiments/final-real-applications/sched-upstream-20261202/applications.py cohort. It reuses ext4_together.py: one Native guest, 4 vCPUs, 2048 MiB, host CPUs 0–3, the existing snapshot-backed workload-data.ext4 disk, PostgreSQL/Redis/nginx servers at once, a original / b machine-wide component / c component selected for /sys/fs/cgroup/nginx-wakeup / d original. The existing runner supplies 5-second warmup and 40-second measured windows (75-second controller segments), PostgreSQL c16/j4, HTTP wrk t4/c32 and Redis 32 clients. Config, code and scripts are pushed before submission. Every output remains, and this cohort runs once.
