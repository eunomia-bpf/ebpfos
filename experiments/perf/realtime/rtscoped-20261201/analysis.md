# Case 3 scoped arm: diagnostic guests and the arms with five per-cycle entries left Native (2026-12-01)

Measured values only. Every run below stays; each is one run. Raw output is under
`raw/realtime/20261201-rtscoped-*` (tree edit-loop-native). Reducer outputs and arm metrics are in this folder
(`diag-<job>.json`, `final-<arm>-<job>-metrics.json`). Runner: `tools/eval/workloads/realtime.py`
(`--ros2-diagnostic`, `--loop-native-function`), reducer `tools/eval/workloads/ros2_diagnostic_report.py`,
per-call probe `experiments/perf/realtime/scope_probe.c`.

## Diagnostic guests (trace of the loop thread; scoped = process scope, package final-real-components/loop/candidate)

Each guest: 4 vCPUs, 4 GiB, ros2_control 1 kHz at SCHED_FIFO 50, pgbench and stress-ng as in the recorded protocol, event
trace (sched_wakeup, sched_switch, sched_migrate_task, irq, softirq, hrtimer, raw_syscalls for the loop thread) plus entry
probes on Native function bodies. Tracing is on during the interval, so timings include its cost.

| Job | Commit | Arm | Loop thread cycles | wakeup-to-run p50 / p99 / p999 / max (us) | wakeup-to-run over 100 / 500 / 1000 us | Cycles with run wall > 1000 us | Cycles preempted (by), off-CPU | irq+softirq in on-CPU segments, cycles > 1000 us | Host load1 max / vCPU wait ms |
|---|---|---|---|---|---|---|---|---|---|
| 3374 | 025bb3947b | control | 14,792 | 3 / 111 / 500 / 1,667 | 183 / 14 / 3 | 254 | 2 (migration/3, migration/0), 37 us | 69 us | 28.79 / 1,261.6 |
| 3373 | 025bb3947b | scoped, 853 entries | 18,811 | 3 / 75 / 265 / 4,545 | 95 / 7 / 1 | 49 | 3 (migration/0), 450 us | 429 us | 8.88 / 2,403.6 |
| 3389 | 2b7b9bb59b | scoped, 848 entries (5 Native) | 17,668 | 15 / 112 / 700 / 4,736 | 209 / 23 / 10 | 201 | 2 (migration/1, migration/0), 497 us | 149 us | 10.04 / 8,435.2 |

Controller statistics of the same guests (execution us, executions over 1000 us): 3374 control median 71.0, p99 787.7,
p999 1,567.2, max 3,926.7, 71 of 14,093; 3373 scoped median 71.3, p99 207.1, p999 395.9, max 859.7, 0 of 13,370; 3389
scoped (5 Native) median 70.0, p99 250.5, p999 504.7, max 1,445.9, 7 of 12,346. Per-CPU irq 0 to 2.7 ms and softirq 42 to
101 ms over the traced interval in all three; longest single softirq 0.3 to 6.1 ms (per CPU in the json files). Guest
steal ticks 0 in all.

Entry probes (Native bodies entered, loop thread / other tasks). Scoped 853 entries (3373): `__schedule` 0 / 261,970,
`pick_next_task_fair` 0 / 249,112, `do_nanosleep` 0 / 47, `hrtimer_nanosleep` 0 / 47, `try_to_wake_up` 323 / 174,019,
`enqueue_task_fair` 1,092 / 205,892, `ttwu_do_activate` 1,084 / 216,990, `update_curr` 1,030 / 749,381,
`wakeup_preempt` 1,092 / 224,441. Control (3374): `__schedule` 14,618 / 284,647, `pick_next_task_fair` 14,731 / 273,237,
`do_nanosleep` 14,649 / 42, `hrtimer_nanosleep` 14,646 / 42, `try_to_wake_up` 26,734 / 154,277, `enqueue_task_fair`
5,673 / 161,867. Scoped 848 entries (3389): `__schedule` 16,034 / 266,275, `do_nanosleep` 15,802 / 49,
`hrtimer_nanosleep` 15,797 / 49, `try_to_wake_up` 27,565 / 150,659 (the five Native entries), `pick_next_task_fair`
0 / 158,954, `put_prev_set_next_task` 0 / 14,897, `enqueue_task_fair` 830 / 127,609, `update_curr` 764 / 449,095,
`activate_task` 764 / 137,361.

Publication receipts: 3373 trusted 1,020 / verified 0, linked 853, restored 853, errors 0; 3389 trusted 1,020 / verified 0,
linked 848, restored 848, errors 0 (image-link returncode -2 in both, as in jobs 2492 and 2508).

Syscalls of the loop thread (3373 / 3374): futex mean 34.1 / 46.6 us, clock_nanosleep mean 919.2 / 917.7 us
(p99 1,230 / 1,417 us).

## Per-call probe, same binary inside and outside the scope (ns, mean / p50 / p99; 20,000 calls, 4,000 for the sleeps)

| Call | 3372 child of manager shell | 3372 outside | 3373 scoped | 3373 outside | 3389 scoped (5 Native) | 3389 outside |
|---|---|---|---|---|---|---|
| sched_yield | 166.7 / 130 / 160 | 164.5 / 130 / 200 | 236.2 / 200 / 250 | 164.9 / 130 / 170 | 243.2 / 170 / 230 | 176.1 / 130 / 170 |
| sched_setaffinity | 198.7 / 170 / 210 | 222.8 / 210 / 280 | 251.9 / 230 / 290 | 195.3 / 170 / 210 | 282.7 / 220 / 300 | 202.7 / 170 / 210 |
| getrusage | 226.1 / 200 / 250 | 225.6 / 200 / 270 | 261.5 / 230 / 290 | 237.9 / 200 / 250 | 321.4 / 230 / 320 | 262.0 / 200 / 250 |
| clock_gettime process cputime | 181.6 / 150 / 190 | 177.9 / 150 / 210 | 209.4 / 180 / 181 | 176.7 / 150 / 180 | 259.7 / 170 / 280 | 189.4 / 150 / 190 |
| nanosleep 50 us (total) | 190,096 / 151,363 / 736,047 | 154,334 / 126,903 / 301,317 | 167,235 / 146,583 / 412,720 | 135,562 / 116,763 / 360,679 | 225,065 / 153,033 / 1,278,000 | 132,832 / 108,902 / 363,758 |
| clock_nanosleep absolute, lateness | 94,836 / 71,393 / 350,549 | 85,547 / 79,443 / 188,016 | 115,931 / 67,083 / 741,448 | 80,255 / 63,003 / 261,627 | 97,260 / 72,513 / 369,690 | 79,909 / 55,643 / 295,878 |

Job 3372 ran with the loop outside any scope, so both of its columns are unscoped. Its ROS 2 command-line steps returned
1 (Python module `packaging` absent from the staged payload; copied into the app base
`usr/lib/python3/dist-packages/packaging` before jobs 3373 onward); the controller and trace were recorded. Job 3371
(scoped, same package and commit as 3372) has the same command-line return codes and traced with an empty thread filter
(thread table columns misread; fixed in 025bb3947b).

## Plan variants that did not publish (every run kept)

| Job | Commit | Change to the plan | Result |
|---|---|---|---|
| 3376 | 3a2e5dbe89 | package copy with 9 plan lines removed (`__schedule`, `pick_next_task_fair`, `try_to_wake_up`, `ttwu_do_activate`, `wakeup_preempt`, `enqueue_task_fair`, `update_curr`, `do_nanosleep`, `hrtimer_nanosleep`) | image-link returncode -2 after 8 functions, trusted 0, linked 0; manager did not start (spawner 1) |
| 3381 | b5459a0efe | the same 9 lines removed from the plan in the runner | the same: 8 functions, trusted 0, linked 0 |
| 3387 | b5459a0efe | 5 lines removed (`__schedule`, `try_to_wake_up`, `ttwu_do_activate`, `do_nanosleep`, `hrtimer_nanosleep`) | the same: 11 functions, trusted 0, linked 0 |
| 3389 | 2b7b9bb59b | the 5 lines kept and marked `0<TAB>table` (loaded for operations tables, not linked as entries) | published: trusted 1,020, linked 848, restored 848 |

`operations.tsv` of the package names `pick_next_task_fair`, `wakeup_preempt`, `enqueue_task_fair` and `update_curr`
(the scheduler class tables).

## Arms with the 5-Native plan (commit 2b7b9bb59b), one run each, recorded protocol

Commands: control = job 1725's command; scoped = `--loop-package .../final-real-components/loop/candidate --loop-mode
process --retain-loop-version --bootstrap-package .../ptview-retain-20261128/package` plus five `--loop-native-function`;
machine-wide = the same with `--loop-mode shared` and no bootstrap package (job 1704's form); PREEMPT_RT = job 2009's
command with `--boot-image /workspaces/store/stock-rt-7.1.8-20261127/vmlinuz-7.1.8+deb13-rt-amd64`. All use
`--ros2-statistics --pilot-image native --guest-console-seconds 600`, and the Native `--map-create-package` except PREEMPT_RT.

| Arm | Job | Execution samples | Over 1000 us | Share | median / p99 / p999 / max (us) | Completion interval p99 / p999 / max (us) | Missing attempts | PostgreSQL TPS / p99 ms | Host load1 max / vCPU wait ms | Joint position | Publication |
|---|---|---|---|---|---|---|---|---|---|---|---|
| control | 3392 | 18,822 | 12 | 0.064% | 62.6 / 312.8 / 713.3 / 7,312.9 | 3,605 / 5,207 / 753,297 | 2,529 | 482.1 / 186.9 | 19.29 / 8,268.7 | [1.0] | none |
| scoped, process scope | 3393 | 15,895 | 40 | 0.252% | 67.8 / 338.2 / 3,649.6 / 14,718.9 | 4,742 / 6,794 / 85,199 | 2,484 | 420.3 / 273.8 | 11.67 / 19,647.9 | [1.0] | trusted 1,020, linked 848, restored 848, errors 0 |
| machine-wide | 3394 | 10,796 | 62 | 0.574% | 75.3 / 804.7 / 3,220.2 / 10,536.1 | 3,507 / 4,732 / 107,226 | 2,655 | 269.8 / 793.0 | 11.93 / 2,843.1 | [1.0] | trusted 1,020, linked 848, restored 848, errors 0 |
| PREEMPT_RT | 3395 | 18,308 | 49 | 0.268% | 49.9 / 200.1 / 3,187.1 / 4,484.5 | 4,097 / 6,400 / 176,290 | 946 | 1,230.9 / 71.0 | 12.89 / 18,277.9 | [1.0] | none |

Statuses: spawner, robot-description, controllers, command, position, database-client and stress 0 in all four;
controller-manager wrapper status 1 in 3393 and 3394 (as in jobs 2492 and 2508), 0 in 3392 and 3395. Jobs 3393 and 3394
exit 1 for that status; 3392 and 3395 exit 0. Earlier recorded values stay beside these: control 1725 0.759%
(143 of 18,849), machine-wide 1704 0.130% (20 of 15,394), PREEMPT_RT 2009 0.108% (20 of 18,555), scoped groups of jobs
2492 and 2508 0.354% to 0.587%.
