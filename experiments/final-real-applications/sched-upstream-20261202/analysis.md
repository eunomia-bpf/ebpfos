# Upstream fair-class release selection and run-queue layouts

Current result: eight no-timing checks (3409-3416) emitted completion markers with 0 client errors and 0 serial kernel diagnostic lines. Timed cohort 3417 on 7d6b2f5a20b770d8a3b6a2954225fe4decdb9a5c returned 0 with four exported windows, 62 published/restored entries, 0 client errors and 0 serial kernel diagnostic lines. Earlier timed cohort 3408 remains recorded with its halt and absent application results. No function was isolated.

Earlier result: correctness job 3407 returned 0 with 62 entries published/restored, zero client errors and zero WARNING/BUG/Oops diagnostic matches in its exported kernel log. The single formal cohort, job 3408 on ffa93e9456, returned 1 after BUG/Oops and kernel panic at bpf_operations_set_put+0xa/0x40. Its four-window application outputs were not exported. The full observed result and absent fields are recorded below and in applications.csv; no cohort was repeated.

Task sched-upstream, paper item 1. The requested comparison is a complete upstream fair class replacing the frozen Native implementation while PostgreSQL, Redis and nginx remain running, followed by one original / machine-wide / service-cgroup / original cohort. Step 1 says to record an exact layout difference and stop when the selected release does not keep the image's run-queue and sched_entity layouts. The initial run stopped there; the coordinator subsequently authorized the frozen-header adaptation recorded in [adaptations.md](adaptations.md).

Frozen kernel: c6426300d83284b1a41d6fc039ca20944912e017, Linux 7.1.8. Image: /workspaces/store/trees/edit-loop-native/inputs/native.vmlinux. No kernel, image, verifier, loader or producer was changed. At the initial layout stop, no component had been produced, no guest had been started and no timing cohort had been submitted. The later component and correctness work is recorded under the coordinator continuation and adaptations.md.

## Release source observations

Files were retrieved from the upstream stable repository, for example [v7.2 fair.c](https://raw.githubusercontent.com/gregkh/linux/v7.2/kernel/sched/fair.c), [v7.2 sched.h](https://raw.githubusercontent.com/gregkh/linux/v7.2/kernel/sched/sched.h), and [v7.2-rc1 sched.h](https://raw.githubusercontent.com/gregkh/linux/v7.2-rc1/kernel/sched/sched.h). Each raw file remains in /workspaces/store/trees/edit-loop-native/raw/sched-upstream/discovery or the layout run directories below. These are flat source inputs, not another kernel checkout or build.

| Release | fair.c bytes | Comparison to frozen fair.c |
|---|---:|---|
| v7.1.9 | 395006 | identical |
| v7.1.10 | 395006 | identical |
| v7.1.11 | 395006 | identical |
| v7.1.12 | 395006 | identical |
| v7.1.13 | 395006 | identical |
| v7.2-rc1 | 429745 | differs |
| v7.2 | 429768 | differs |

The v7.1.14, v7.1.15 and v7.1.16 raw fair.c URLs returned HTTP 404. No source content is claimed for them. This is a record of the candidates examined, not a statement about every upstream release.

## Host layout comparison

The probe reuses the frozen kernel/sched/.fair.o.cmd compiler flags and generated configuration through the existing frontend_command helper. It includes the frozen sched.h, then declares the complete upstream rq and dl_rq records with release_ names; rq's nested dl_rq uses the upstream declaration. Remaining nested dependencies retain frozen types. It compiles an ordinary x86 host object with DWARF, not a kernel or component. This isolates a concrete run-queue layout change; it does not establish a complete upstream ABI match.

pahole reads Native BTF and the probe DWARF. Frozen rq and dl_rq in the probe have the same top-level member offset/size sequences as Native BTF: 56/56 and 10/10 rows respectively. Both selected releases have identical cfs_rq and sched_entity declarations to the frozen source. Native sizes for those records are 256 and 256 bytes. CONFIG_SCHED_CACHE is not defined in the frozen configuration; the additional rq cache fields in the upstream header do not enter this probe. The unconditional new dl_rq.curr pointer does.

| Field or size, bytes | Native image | v7.2-rc1 probe | v7.2 probe |
|---|---:|---:|---:|
| sizeof(dl_rq) | 104 | 112 | 112 |
| dl_rq.curr | absent | 48 | 48 |
| dl_rq.pushable_dl_tasks_root | 48 | 56 | 56 |
| dl_rq.running_bw | 64 | 72 | 72 |
| sizeof(rq) | 3136 | 3136 | 3136 |
| rq.fair_server | 2152 | 2160 | 2160 |
| rq.nr_uninterruptible | 2424 | 2432 | 2432 |
| rq.dl_server | 2432 | 2440 | 2440 |
| rq.next_balance | 2456 | 2464 | 2464 |
| rq.prev_mm | 2464 | 2472 | 2472 |
| rq.clock_task | 2496 | 2496 | 2496 |

The outer rq size stays the same because later alignment absorbs the eight bytes; the intervening member offsets change. The retained declarations.patch also records the upstream sched_class interface change: balance loses its prev argument and pick_next_task is removed. No adapter was added and no partial scheduler replacement was substituted.

## Commands and retained runs

All commands ran through the coordinator's Workspace shell transport. These short host probes were not queue submissions; job id is host-shell. Raw root R = /workspaces/store/trees/edit-loop-native/raw/sched-upstream. Code commits were pushed before compilation.

| Run | Code commit | Raw directory under R | Recorded outcome |
|---|---|---|---|
| host preparation | before ade4cf980e | layout-v7.2 | prepare-only returned 0, guest false |
| host compile | ade4cf980e | layout-v7.2 | compiler returned 1: expected semicolon after struct at layout.c:297; the declaration extractor omitted rq's trailing alignment attribute and semicolon |
| host compile and layout dumps | 0171c1e9a6 | layout-v7.2-aligned | compiler returned 0; all 9 pahole commands returned 0 |
| host compile and layout dumps | 6fd22895de | layout-v7.2-rc1 | compiler returned 0; all 9 pahole commands returned 0 |

The first aligned run used the same dump labels for the image and frozen probe. The later-completing write occupied those files. The image rq/dl_rq BTF dumps were then read separately into image-rq.txt/image-dl_rq.txt in that directory; both returned 0. Commit 6fd22895de separates all image/probe names. Earlier compile logs and objects remain. No application cohort was repeated.

pahole v1.25 prints Unknown kind 17 diagnostics for Native BTF declaration tags. Those stderr files remain alongside stdout; no diagnostics were used as scheduler runtime observations. The exact layout counterexample above also has the frozen-header probe comparison beside image BTF. No scheduler runtime state, serial warnings, BUG, Oops, publication or client-error observation exists for this task.

Reproduce the host comparison from the committed script, choosing a fresh output directory to preserve each run:

```sh
python3 experiments/final-real-applications/sched-upstream-20261202/layout.py \
  --tree /workspaces/store/trees/edit-loop-native \
  --release v7.2-rc1 \
  --out /workspaces/store/trees/edit-loop-native/raw/sched-upstream/layout-v7.2-rc1
```

Use --prepare-only for the host preparation command; --release v7.2 selects the other examined declaration set. preparation.json records the complete compiler command, source URLs, kernel commit and build flags. result.json records every pahole command and return code. Source declarations and all layout text remain in each raw directory; results.csv carries each numeric comparison with code commit and host-shell job identity.

## Initial layout boundary

The requested unchanged-layout condition is not met by the examined v7.2-rc1/v7.2 rq declarations. The examined v7.1 stable successors have identical fair.c. Work stops at step 1 as requested. Steps 2–4, whole-fair component production, live_entries.py target acceptance, guest correctness and the four-window application cohort have not run. There is no queued job to wait for. The coordinator receives the exact layout difference; proceeding requires a different upstream candidate that keeps the frozen layouts or a revised task boundary. This record makes no claim about application effects or about every upstream release.


## Coordinator continuation: v7.2 logic with frozen layouts

The coordinator authorized compiling v7.2 kernel/sched/fair.c over the frozen 7.1.8 headers, adapting only missing or changed statements and recording each one. The initial layout observations above remain. [adaptations.md](adaptations.md) lists the 11 changes, proposal line numbers, source locations and reasons. The host adapted syntax check and producer dry run each returned 0. The next operation is queued production through the existing source.py pipeline. Component, publication and application counts are pending; the four-window cohort has not been submitted.


## Continuation checkpoint: correctness job 3407

Commits 8384aa133a (complete fair.c proposal with 11 adaptations), bb4f01808b (application runner and bound metadata), bab37d8a90 (finite SQL client checks), and 5d358f6185 (zero-row operations-table staging) were committed and pushed on their exact origin/main parents. Job 3405 produced the source package, then returned 1 in the summary wrapper as recorded in adaptations.md. The package metadata follow-up records 64 entries, 62 text targets, 0 operation-table rows, 64 requested auto tiers and 0 live-entry refusals. This is not a loaded or verified-tier count.

Correctness job 3406, code bab37d8a90, returned 1; publication was not attempted, image-link return -22, loaded/published/restored programs or entries 0. Before and after image-link exit, each application check group completed PostgreSQL 20, HTTP 20 and Redis 40 operations, each with 0 errors; both pg_amcheck rc were 0. Serial WARNING/BUG/Oops matches were 0. Its complete output remains at raw/sched-upstream/correctness. The global check group did not execute. adaptations.md records the blank row inserted into the empty operations table and the correction without a loader/kernel change.

Host correctness and cohort preparation after the table correction each returned 0, files 1534 and live-entry refusals 0. Correctness job 3407 was submitted on 5d358f6185d003b8c4e1c6e822cd9905518095ad, trial 1796206037745949892; request command is python3 experiments/final-real-applications/sched-upstream-20261202/applications.py correctness. Its new raw directory is /workspaces/store/trees/edit-loop-native/raw/sched-upstream/correctness-2. The queue reports Running. No formal application cohort has been submitted. The next step depends on this job's publication/restoration, client and serial results; only afterward does the single planned four-window cohort run. Full commands and retained output paths are in the same record directory.


## Correctness job 3407: recorded checks

Code 5d358f6185d003b8c4e1c6e822cd9905518095ad; job 3407; trial 1796206037745949892; raw /workspaces/store/trees/edit-loop-native/raw/sched-upstream/correctness-2. Queue receipt return code 0, guest launch 0, loader 0. Published/restored entries 62/62, operations 0/0, publication/restoration errors 0/0, refused 0, pipeline_bugs 0. Actual loaded tier: verified 0, trusted 64. The receipt's separate function_counts says verified 64/trusted 0; it is not the runtime loaded tier. Trusted/compat execution provides isolation and does not establish static verification.

| Correctness phase | PostgreSQL completed/errors | HTTP completed/errors | Redis completed/errors | pg_amcheck rc | Client rc (PG/HTTP/Redis) |
|---|---:|---:|---:|---:|---|
| before publication | 20/0 | 20/0 | 40/0 | 0 | 0/0/0 |
| published machine-wide | 20/0 | 20/0 | 40/0 | 0 | 0/0/0 |
| restored | 20/0 | 20/0 | 40/0 | 0 | 0/0/0 |

The complete serial log has 0 WARNING/BUG/Oops matches. The package's 62 text targets were accepted by live_entries.py with 0 refusals. nginx is selected for the scoped window from its completed body checks, without a rate/latency-based choice. The measured publication control interval is 35217197914 ns; final detach is 476460 ns. They are loader control intervals, not application pause measurements. Raw stdout also retains program_id_lookup results: 62 return 0 and the two non-text-only programs return -2 after detach; no retirement claim is made.

The single formal cohort command is python3 experiments/final-real-applications/sched-upstream-20261202/applications.py cohort. It reuses ext4_together.py: one Native guest, 4 vCPUs, 2048 MiB, host CPUs 0–3, the existing snapshot-backed workload-data.ext4 disk, PostgreSQL/Redis/nginx servers at once, a original / b machine-wide component / c component selected for /sys/fs/cgroup/nginx-wakeup / d original. The existing runner supplies 5-second warmup and 40-second measured windows (75-second controller segments), PostgreSQL c16/j4, HTTP wrk t4/c32 and Redis 32 clients. Config, code and scripts are pushed before submission. Every output remains, and this cohort runs once.


## Formal cohort job 3408

Command: `python3 experiments/final-real-applications/sched-upstream-20261202/applications.py cohort`. Code/configuration commit ffa93e945688919e9201e121dcd297a8446fc69a was pushed before submission. Job 3408, trial 1796206408023274938; Pueue start 2026-12-02T10:13:30.514994510Z, end 2026-12-02T10:16:32.303920836Z, return code 1. Raw directory: /workspaces/store/trees/edit-loop-native/raw/sched-upstream/cohort. Foreground Pueue waits were used; no second cohort was submitted.

The retained run-command.json.gz records Native bzImage, 4 vCPUs, 2048 MiB, QEMU KVM/host CPU and the existing workload-data.ext4 input with snapshot=on. pinning.json records vCPU 0/1/2/3 on host CPU 0/1/2/3 respectively. run-memory.json.gz records free_mib_before 22450, reserve_mib 12288, guest_mib 3072, waited_seconds 0, peak_rss_kib 789508 and configured_ram_mib 2048. host-contention.jsonl retains 131 measured samples. No placement/contention cause is inferred.

The full run-serial.log.gz records the retained map_create dependency loaded trusted (program id 7, JIT length 12890) with linked 1, followed by CASE_REALTIME_START. It then records:

```text
BUG: unable to handle page fault for address: 00000000c0000000
#PF: supervisor write access in kernel mode
#PF: error_code(0x0002) - not-present page
Oops: Oops: 0002 [#1] SMP
CPU: 1 UID: 0 PID: 133 Comm: nginx
RIP: 0010:bpf_operations_set_put+0xa/0x40
RDI: 00000000c0000000
Call Trace:
 <IRQ>
 operations_owner_rcu+0x2a/0x40
 rcu_core+0x281/0x520
 handle_softirqs+0xe5/0x2d0
 do_softirq+0x3a/0x50
 </IRQ>
Kernel panic - not syncing: Fatal exception in interrupt
```

The full register dump, task stack, flags, kernel version and code bytes remain in the compressed serial file (4154 bytes decoded). The callback serial.log has 855 bytes and omits the final fault chunk; the canonical QEMU transcript above supplies that tail. The serial records 1 BUG line, 1 Oops line and 1 Kernel panic line. The root cause and active selection/window at the fault are not determined by the retained output. No cause is assigned to a particular scheduler statement, host condition or service cgroup.

The guest did not emit RT_COMPONENT_COMPLETE. The worker raised `RuntimeError: run guest incomplete`. No run-output.tar.gz, exported run/ directory, image-link receipt, controller markers or fair-result.json exists for this cohort. Therefore no per-window requests/s, p50, p99, completed count, client-error count, CAL/request, RES/request, per-window host metrics, data-check result, scheduler publication/restoration count or switch interval was exported. Empty cells in applications.csv mean not exported, not zero; each planned window remains listed.

| Planned window | PostgreSQL TPS / p99 ms | nginx requests/s / p99 ms | Redis SET requests/s / p99 ms | Redis GET requests/s / p99 ms | Client/data/publication result |
|---|---|---|---|---|---|
| a original | not exported | not exported | not exported | not exported | not exported |
| b machine-wide fair component | not exported | not exported | not exported | not exported | not exported |
| c fair component for nginx cgroup | not exported | not exported | not exported | not exported | not exported |
| d original | not exported | not exported | not exported | not exported | not exported |

This one cohort supplies the recorded kernel fault and no exported application comparison. No rate is reconstructed from host samples or elapsed time. Kernel, image, verifier and Native remain frozen. The next technical investigation is the recorded operations-owner RCU path and its pointer; the available stack alone does not establish where that pointer originated. No second performance cohort was submitted.

## Serial comparison for all three application runs

The same diagnostic search was applied to the complete QEMU transcripts and available exported kernel logs for jobs 3406, 3407 and 3408. The expression is WARNING: / BUG: / Oops: / Kernel panic. Each transcript also has one Redis user-process `# WARNING Memory overcommit must be enabled!` message; no sysctl was changed.

| Job | Full serial decoded bytes | Kernel diagnostic lines in serial | Exported kernel-log bytes | Kernel diagnostic lines in kernel log | Redis overcommit warning lines |
|---|---:|---:|---:|---:|---:|
| 3406 | 40201 | 0 | 14125 | 0 | 1 |
| 3407 | 51717 | 0 | 14057 | 0 | 1 |
| 3408 | 4154 | 3 | not exported | not exported | 1 |

The 3407 counts and tier distinctions above are unchanged. applications.csv retains the 3406/3407 correctness groups and all four planned 3408 windows with job id and code commit. Raw logs remain at their separate paths; none of these runs is removed.


## Producer definition records

The proposed translation unit produced 126 lowering records in raw/sched-upstream/component-v7.2/component/compiled/compilation.json, with stage counts {"compiled": 126}. That file retains each definition name and its producer result. The bound entry list has 64 entries and 64 unique targets; package/functions.tsv has 64 member rows. These are distinct stages from the 614 requested names in config.json. The final Native-bound package has 62 text targets and 0 operations-table rows. Actual 3407 loading/publication numbers, including the trusted execution tier, are recorded separately above.


## Subset runs

Code: 2eb4cb886a50fed61cfa9ddcb01e21136f7cbae7. Kernel c6426300d83284b1a41d6fc039ca20944912e017, Native image and workload disk unchanged. Each queued run used applications.py subset, the existing four-window controller and service setup, with finite clients instead of measured clients. Window order: a Native, b machine-wide component, c component for /sys/fs/cgroup/nginx-wakeup, d Native. The generated controller segment is 70 seconds (5 + 40 + 25); the earlier description of 75 seconds above does not match the generated command. No application throughput or latency is measured by these checks.

Only image.tsv and functions.tsv rows are filtered. Both non-text members, cpu_util and update_cfs_rq_load_avg, remain in every package. operations.tsv has 0 rows and retains the source bytes. The two 62-target packages have image.tsv, functions.tsv and operations.tsv byte-identical to the existing source package. All eight host prepare-only commands returned 0 before submission, with 0 live-entry refusals.

Raw root S = /workspaces/store/trees/edit-loop-native/raw/sched-upstream/subset-runs. Each subset directory holds subset.json, subset-result.json, run-serial.log.gz and exported run/ files. S/submissions.jsonl retains every job's request, trial path and function names. The diagnostic expression applied to the full QEMU transcript is WARNING: / BUG: / Oops: / Kernel panic; the Redis user-process overcommit message is excluded.

| Job | Subset | Text targets | Published/restored entries | Loaded verified/trusted | Queue/loader rc | RT_COMPONENT_COMPLETE count | Serial diagnostic lines | Serial bytes |
|---|---|---:|---:|---:|---|---:|---:|---:|
| 3409 | half-0 | 31 | 31/31 | 0/33 | 0/0 | 1 | 0 | 63349 |
| 3410 | half-1 | 31 | 31/31 | 0/33 | 0/0 | 1 | 0 | 63089 |
| 3411 | half-0-0 | 15 | 15/15 | 0/17 | 0/0 | 1 | 0 | 47909 |
| 3412 | half-0-1 | 16 | 16/16 | 0/18 | 0/0 | 1 | 0 | 47289 |
| 3413 | half-1-0 | 15 | 15/15 | 0/17 | 0/0 | 1 | 0 | 49565 |
| 3414 | half-1-1 | 16 | 16/16 | 0/18 | 0/0 | 1 | 0 | 47477 |
| 3415 | full-0 | 62 | 62/62 | 0/64 | 0/0 | 1 | 0 | 95262 |
| 3416 | full-1 | 62 | 62/62 | 0/64 | 0/0 | 1 | 0 | 95178 |

For every job and each of its four windows (32 windows total): PostgreSQL completed/errors 20/0, HTTP 20/0, Redis 40/0; client rc PG/HTTP/Redis 0/0/0; window launch rc 0; pg_amcheck rc 0; nginx byte comparison rc 0; Redis checked/bad 20/0 and DBSIZE 20. Guest launch rc 0, publication/restoration errors 0/0 and ended-before-window-finished count 0 in every run. Loaded trusted/compat execution supplies isolation, not static verification.

Function sets (lexicographic split):

- half-0-0: `__dequeue_entity`, `__enqueue_entity`, `__update_idle_core`, `active_load_balance_cpu_stop`, `arch_asym_cpu_priority`, `attach_entity_load_avg`, `avg_vruntime`, `can_migrate_task`, `choose_idle_cpu`, `dequeue_entities`, `dequeue_task_fair`, `detach_entity_load_avg`, `detach_task`, `enqueue_task_fair`, `entity_lag`.
- half-0-1: `fair_server_pick_task`, `get_rr_interval_fair`, `hrtick_start_fair`, `migrate_task_rq_fair`, `min_vruntime_cb_rotate`, `need_active_balance`, `pick_next_entity`, `pick_next_task_fair`, `pick_task_fair`, `place_entity`, `post_init_entity_util_avg`, `preempt_sync`, `print_cfs_stats`, `prio_changed_fair`, `put_prev_task_fair`, `remove_entity_load_avg`.
- half-1-0: `requeue_delayed_entity`, `reweight_task_fair`, `rq_offline_fair`, `rq_online_fair`, `sched_balance_find_dst_cpu`, `sched_balance_rq`, `sched_balance_trigger`, `sched_use_asym_prio`, `select_idle_core`, `select_task_rq_fair`, `set_cpus_allowed_fair`, `set_next_buddy`, `set_next_task_fair`, `set_task_max_allowed_capacity`, `switched_from_fair`.
- half-1-1: `switched_to_fair`, `switching_from_fair`, `task_dead_fair`, `task_fork_fair`, `task_tick_fair`, `update_curr`, `update_curr_fair`, `update_deadline`, `update_group_capacity`, `update_load_avg`, `update_protect_slice`, `update_se`, `vruntime_eligible`, `wakeup_preempt_fair`, `yield_task_fair`, `yield_to_task_fair`.

3409 half-0 = half-0-0 union half-0-1. 3410 half-1 = half-1-0 union half-1-1. 3415 full-0 and 3416 full-1 each contain all four listed sets, 62 text targets, 64 image rows and 64 function rows; omitted functions: 0.

Eight runs emitted completion markers; halt count 0. No function or small group was isolated. Job 3408 on ffa93e945688919e9201e121dcd297a8446fc69a remains recorded above with 1 BUG, 1 Oops and 1 Kernel panic line, no completion marker and no exported application windows. The coordinator subsequently requested one timed four-window cohort using the complete package after these eight check runs; the original 3408 output and all eight check outputs remain.


## Timed cohort after subset runs: job 3417

Code/configuration commit 7d6b2f5a20b770d8a3b6a2954225fe4decdb9a5c; job 3417; trial 1796210359392090925. The coordinator requested this one timed cohort after all eight checks above emitted completion markers, including both 62-target runs. Earlier job 3408 remains a separate halted cohort with no exported windows. No function is omitted from the 62-target package.

Command: `python3 experiments/final-real-applications/sched-upstream-20261202/applications.py cohort --out /workspaces/store/trees/edit-loop-native/raw/sched-upstream/cohort-after-subsets`. Host prepare-only rc 0, files 1534, live-entry refusals 0. Generated after-map-create.sh, launch-prepared.sh, win.sh and check.sh were byte-identical to job 3408 before submission. Same frozen Native kernel/image, disk snapshot, 4 vCPUs, 2048 MiB, host CPUs 0/1/2/3, 5-second warmup and 40-second measurements; generated controller segments 70 seconds. Windows a/d select Native execution while the loaded component graph remains resident; b selects the complete fair component machine-wide; c selects it for nginx cgroup.

Pueue start 2026-12-02T11:19:20.126575121Z, end 2026-12-02T11:25:03.708005414Z, receipt rc 0; guest launch/loader rc 0/0. Full serial decoded bytes 1007329; RT_COMPONENT_COMPLETE count 1; WARNING/BUG/Oops/Kernel panic diagnostic lines 0.

All following tables are job 3417, commit 7d6b2f5a20b770d8a3b6a2954225fe4decdb9a5c. Original precision is retained. Rate is TPS for PostgreSQL and requests/s for HTTP and each Redis operation. The PostgreSQL operation value SELECT in the metric rows is the inherited runner label; the guest win.sh invokes the default pgbench transaction without -S, as recorded in the original TPC-B-like setup. Redis p50/p99 and rate retain the existing runner aggregation; p99_max_ms and rounds are listed separately.

| window | service | operation | requests | rate | p50_ms | p99_ms | p99_max_ms | rounds | seconds | errors | rc |
|---|---|---|---|---|---|---|---|---|---|---|---|
| a | postgres | SELECT | 17118.0 | 429.953011 | 27.262 | 174.939 |  |  | 40.080000000000005 | 0 | 0 |
| a | nginx | HTTP | 759371 | 18943.36 | 1.59 | 6.8 |  |  | 40.1 | 0 | 0 |
| a | redis | SET | 90000 | 4218.6176310368855 | 6.6994444444444445 | 16.623 | 22.143 | 9 | 40.419999999999995 | 0 | 0 |
| a | redis | GET | 90000 | 4843.6574827388185 | 5.462111111111111 | 16.372333333333334 | 30.271 | 9 | 40.419999999999995 | 0 | 0 |
| b | postgres | SELECT | 16194.0 | 405.149872 | 29.21 | 177.659 |  |  | 40.06999999999999 | 0 | 0 |
| b | nginx | HTTP | 747626 | 18650.5 | 1.62 | 6.65 |  |  | 40.099999999999994 | 0 | 0 |
| b | redis | SET | 90000 | 4122.389955710697 | 6.6932222222222215 | 17.30655555555556 | 22.751 | 9 | 40.879999999999995 | 0 | 0 |
| b | redis | GET | 90000 | 4777.070245268738 | 5.689666666666667 | 15.493222222222222 | 18.767 | 9 | 40.879999999999995 | 0 | 0 |
| c | postgres | SELECT | 16423.0 | 410.503418 | 29.052 | 169.189 |  |  | 40.06 | 0 | 0 |
| c | nginx | HTTP | 749319 | 18693.35 | 1.61 | 6.72 |  |  | 40.10000000000002 | 0 | 0 |
| c | redis | SET | 90000 | 4318.616846565301 | 6.456777777777777 | 16.715444444444444 | 21.583 | 9 | 40.16 | 0 | 0 |
| c | redis | GET | 90000 | 4715.003326182076 | 5.979444444444444 | 15.581222222222221 | 19.423 | 9 | 40.16 | 0 | 0 |
| d | postgres | SELECT | 15751.0 | 393.757222 | 29.526 | 180.363 |  |  | 40.06 | 0 | 0 |
| d | nginx | HTTP | 797456 | 19889.26 | 1.49 | 6.58 |  |  | 40.110000000000014 | 0 | 0 |
| d | redis | SET | 90000 | 4189.551567465996 | 6.563444444444444 | 17.490555555555556 | 23.727 | 9 | 40.370000000000005 | 0 | 0 |
| d | redis | GET | 90000 | 4846.525744720356 | 5.586555555555556 | 14.819444444444445 | 17.887 | 9 | 40.370000000000005 | 0 | 0 |

CAL/RES fields use the existing runner interrupt differences and each client request denominator.

| window | service | operation | cal_delta | cal_per_request | res_delta | res_per_request |
|---|---|---|---|---|---|---|
| a | postgres | SELECT | 468678 | 27.37924991237294 | 33 | 0.001927795303189625 |
| a | nginx | HTTP | 468830 | 0.6173925525204412 | 33 | 4.345701903285746e-05 |
| a | redis | SET | 469386 | 5.2154 | 35 | 0.00038888888888888887 |
| a | redis | GET | 469386 | 5.2154 | 35 | 0.00038888888888888887 |
| b | postgres | SELECT | 443334 | 27.376435716932196 | 28 | 0.0017290354452266271 |
| b | nginx | HTTP | 443674 | 0.5934437807138864 | 29 | 3.8789448200035846e-05 |
| b | redis | SET | 447593 | 4.973255555555555 | 35 | 0.00038888888888888887 |
| b | redis | GET | 447593 | 4.973255555555555 | 35 | 0.00038888888888888887 |
| c | postgres | SELECT | 471241 | 28.6939657796992 | 28 | 0.001704926018388845 |
| c | nginx | HTTP | 471578 | 0.6293421093019128 | 28 | 3.736726280796296e-05 |
| c | redis | SET | 471974 | 5.2441555555555555 | 29 | 0.0003222222222222222 |
| c | redis | GET | 471974 | 5.2441555555555555 | 29 | 0.0003222222222222222 |
| d | postgres | SELECT | 469915 | 29.833978794997144 | 32 | 0.0020316170401879245 |
| d | nginx | HTTP | 470425 | 0.5899071547521118 | 34 | 4.26355811480508e-05 |
| d | redis | SET | 472168 | 5.246311111111111 | 36 | 0.0004 |
| d | redis | GET | 472168 | 5.246311111111111 | 36 | 0.0004 |

| Window | Guest start/end s | Launch/nginx-bytes/pg_amcheck rc | Redis checked/bad | Redis DBSIZE | Ended-before-finished | Host load1 max | Host wait ms | Samples | Sample span s |
|---|---|---|---|---:|---|---:|---:|---:|---:|
| a | 58.21/98.63 | 0/0/0 | 50/0 | 63158 | 0 | 4.8 | 28.02234 | 35 | 38.794307098 |
| b | 129.03/169.91 | 0/0/0 | 50/0 | 63158 | 0 | 4.34 | 29.9435 | 35 | 38.911892689 |
| c | 198.51/238.67 | 0/0/0 | 50/0 | 63158 | 0 | 4.05 | 29.21361 | 35 | 39.077222162 |
| d | 268.5/308.87 | 0/0/0 | 50/0 | 63158 | 0 | 7.32 | 67.31889 | 35 | 38.879553242 |

pg_amcheck stderr is empty in a; b/c/d each retain the notice that extension amcheck already exists. No error is inferred from that notice.

Publication and controller fields (job 3417, commit 7d6b2f5a20b770d8a3b6a2954225fe4decdb9a5c):

```json
{
  "publication": {
    "linked_operations": 0,
    "restored_operations": 0,
    "returncode": 0,
    "linked_entries": 62,
    "restored_entries": 62,
    "loaded_programs": {
      "verified": 0,
      "trusted": 64
    },
    "publication_attempted": true,
    "publication_error": 0,
    "restoration_error": 0,
    "operations_tables": [],
    "function_counts": {
      "verified": 64,
      "trusted": 0,
      "native": 0
    },
    "refused": 0,
    "pipeline_bugs": 0
  },
  "controller": {
    "selection_scope": {
      "cgroup": null,
      "cgroup_id": null,
      "scoped_predicate_cgroup": "/sys/fs/cgroup/nginx-wakeup",
      "scoped_predicate_cgroup_id": 28,
      "policy_sequence": [
        "image",
        "global",
        "scoped",
        "image"
      ]
    },
    "functions": 62,
    "operations": 0,
    "transitions": [
      {
        "index": 1,
        "selection": 1,
        "begin_ns": 117837477271,
        "end_ns": 117837512011,
        "returncode": 0,
        "errno": 0
      },
      {
        "index": 2,
        "selection": 2,
        "begin_ns": 187838443014,
        "end_ns": 187838492055,
        "returncode": 0,
        "errno": 0
      },
      {
        "index": 3,
        "selection": 0,
        "begin_ns": 257839490170,
        "end_ns": 257839534281,
        "returncode": 0,
        "errno": 0
      }
    ],
    "selections": [
      {
        "segment": 0,
        "variant": "image",
        "returncode": 0,
        "epoch": 2,
        "versions": 1,
        "detached": 0,
        "policy_program_id": 165
      },
      {
        "segment": 1,
        "variant": "global",
        "returncode": 0,
        "epoch": 3,
        "versions": 1,
        "detached": 0,
        "policy_program_id": 166
      },
      {
        "segment": 2,
        "variant": "scoped",
        "returncode": 0,
        "epoch": 4,
        "versions": 1,
        "detached": 0,
        "policy_program_id": 167
      },
      {
        "segment": 3,
        "variant": "image",
        "returncode": 0,
        "epoch": 5,
        "versions": 1,
        "detached": 0,
        "policy_program_id": 165
      }
    ],
    "component_loads": 1,
    "policy_loads": 3,
    "image_only_control": false,
    "segments": 4,
    "detach_returncode": 0,
    "detach_errno": 0,
    "resident_during_baseline": {
      "function_program_count": 62,
      "operations_map_count": 0,
      "reclamation_claim": false
    }
  },
  "retained": {
    "version": "fair/v7.2-frozen-8384aa133a",
    "policy": "whole loaded version; stored-address census incomplete",
    "bytes_jited": 121702,
    "bytes_memlock": 294912,
    "memory_complete": true,
    "released_programs": 0,
    "stored_address_selection": null,
    "memory_boundary": "reported per-program fields; shared maps/BTF, allocator overhead and holder RSS are separate",
    "holder_pid": 869,
    "acquired_ns": 47785593607,
    "release": "guest shutdown; no object teardown claimed",
    "holder_rss_bytes": 17813504,
    "program_count": 64,
    "held_program_ref_count": 64
  }
}
```

Actual loaded tier is verified 0 / trusted 64. The separate function_counts verified 64 / trusted 0 / native 0 is retained as metadata, not substituted for that loaded tier. Trusted/compat execution supplies isolation, not static verification. Retained JIT/memlock fields exclude shared maps/BTF, allocator overhead and holder RSS; released_programs 0 is not an object teardown result.

Resource observations (same job and commit; no samples excluded):

```json
{
  "run_memory": {
    "free_mib_before": 22538,
    "reserve_mib": 12288,
    "guest_mib": 3072,
    "waited_seconds": 0,
    "peak_rss_kib": 817592,
    "configured_ram_mib": 2048
  },
  "pinning": [
    {
      "vcpu": 0,
      "tid": 1774139,
      "host_cpus": [
        0
      ]
    },
    {
      "vcpu": 1,
      "tid": 1774140,
      "host_cpus": [
        1
      ]
    },
    {
      "vcpu": 2,
      "tid": 1774141,
      "host_cpus": [
        2
      ]
    },
    {
      "vcpu": 3,
      "tid": 1774142,
      "host_cpus": [
        3
      ]
    }
  ],
  "contention": {
    "scope": "guest marker window; visible host process namespace; no outlier exclusion",
    "guest_cpu_counters": null,
    "host_samples": 273,
    "host_load1_max": 7.32,
    "host_window_seconds": 316.791559161,
    "host_vcpu_scheduler_deltas": [
      {
        "vcpu": 0,
        "tid": 1774139,
        "runtime_ns": 213485130706,
        "runqueue_wait_ns": 1185872820,
        "timeslices": 118557,
        "sampled_span_seconds": 316.791559161,
        "first_sample_offset_seconds": 0.0,
        "last_sample_offset_seconds": 316.791559161,
        "final_window_sample_readable": true
      },
      {
        "vcpu": 1,
        "tid": 1774140,
        "runtime_ns": 245745618921,
        "runqueue_wait_ns": 726447769,
        "timeslices": 81572,
        "sampled_span_seconds": 316.791559161,
        "first_sample_offset_seconds": 0.0,
        "last_sample_offset_seconds": 316.791559161,
        "final_window_sample_readable": true
      },
      {
        "vcpu": 2,
        "tid": 1774141,
        "runtime_ns": 213303893106,
        "runqueue_wait_ns": 1000246720,
        "timeslices": 120500,
        "sampled_span_seconds": 316.791559161,
        "first_sample_offset_seconds": 0.0,
        "last_sample_offset_seconds": 316.791559161,
        "final_window_sample_readable": true
      },
      {
        "vcpu": 3,
        "tid": 1774142,
        "runtime_ns": 213161694876,
        "runqueue_wait_ns": 935276910,
        "timeslices": 118289,
        "sampled_span_seconds": 316.791559161,
        "first_sample_offset_seconds": 0.0,
        "last_sample_offset_seconds": 316.791559161,
        "final_window_sample_readable": true
      }
    ],
    "host_vcpu_runqueue_wait_ms": 3847.844219
  }
}
```

All raw numbers, per-program records, held references, controller markers, serial output and exported client logs remain under /workspaces/store/trees/edit-loop-native/raw/sched-upstream/cohort-after-subsets. submission.json binds job 3417 to commit 7d6b2f5a20b770d8a3b6a2954225fe4decdb9a5c and its exact request; fair-result.json contains the complete runner result, fair-metrics.csv all 16 metric rows, and run/ the original output files. applications.csv appends the 16 application rows with job id and commit, preserving the earlier 3408 not_exported rows.

Recorded outcomes: job 3408 completion markers 0 and diagnostic lines 3; checks 3409-3416 completion markers 8 and diagnostic lines 0; timed job 3417 completion markers 1 and diagnostic lines 0, client error sum 0 across 16 metric rows. No function was omitted or isolated. The 3408 halt cause remains undetermined; no additional cohort was submitted after 3417.
