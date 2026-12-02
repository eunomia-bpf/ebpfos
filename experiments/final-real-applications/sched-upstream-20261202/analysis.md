# Upstream fair-class release selection and run-queue layouts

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
