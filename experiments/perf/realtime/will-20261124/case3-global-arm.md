# Case 3 on the frozen image: the global arm, and the view defect as its limit

Coordinator 2026-11-25 17:50: case 3 (RQ7, the real-time case study) moves to
USECASE, and this file records its result on the frozen image. This is not a
rebuild: the image, kernel, Native base and every measured setting are
unchanged.

## Why the qualification failed, in one line

Every ROS 2 qualification so far (1637, 1639, 1640, and 1679/1681/1682 with
`raw/ptview-drain-20261125/loop-with-fix`) oopses in `__rmqueue_pcplist`
under

```
copy_table <- ebpfos_ptview_bind <- ebpfos_rule_bind_view <- task_rule_resolve
```

which is the per-task view path of the frozen kernel; a rebind does not drain
lazy borrowers before it frees the page-table copies they may be walking
(`case3-rebind-diagnosis.md`). The fix is a kernel change, so on the frozen
image it can only take effect through a rebuild, and there is none.

## The arm this image supports

Two facts make a publishable arm possible without touching the per-task view:

1. **The path that faults is the scoped one.** `task_rule_resolve`
   (`kernel/kernel/ebpfos/rule_tasks.c:48`) exists for a rule attached to a
   task; it calls `ebpfos_rule_bind_view` (line 62), which composes views and
   calls `ebpfos_ptview_bind` (`kernel_rule.c:230`).
2. **The global path does not use it at all.** With no `--process-tree`, no
   `--cgroup` and no `--objects`, `image-link` takes
   `rt_entry_objects_link` (`runtime/link/image_link.c:1033`), which is
   `BPF_LINK_CREATE` with `attach_type BPF_TRACE_ENTRY` and lands in
   `bpf_entry_link_create` (`kernel/ebpfos/function_entries.c:607`).
   `function_entries.c` never mentions `ptview` (`grep -c ptview` = 0): the
   whole entry switch is text and per-function table work, with no per-mm view.

`--loop-mode shared` is exactly that shape: `bound_loop_command`
(`run.py:64-68`) adds `--process-tree $$` only when the mode is `process`, so
`shared` publishes with no scope argument. The dry run's generated
`after-map-create.sh` line 68 confirms it:

```
/bin/busybox sh -c 'exec /usr/local/bin/image-link --result
/output/publication.json --jit-metadata /rt-version/image.tsv -- ...
```

No `--process-tree`, no `--cgroup`, no `--objects`.

The cgroup mode is not an escape: `--loop-mode workloads` publishes with
`--cgroup`, `image-link` then takes `rt_cgroup_rule_create`
(`image_link.c:1025`), and its crash traces carry the same
`ebpfos_ptview_bind <- ebpfos_rule_bind_view <- task_rule_resolve` frames
(checked in the r9/r10 Native and AOT serials). Only the global publication
skips that path, so `shared` is the one arm this image supports.

## The arms

Both run the existing `ros2-load-pilot` with the loop candidate and the
co-running load (pgbench plus stress-ng), differing only in the image. A
first AoT job, 1705, never started (pueue marked it `Dependency failed`
against 1704's nonzero exit); the AoT row is 1706, submitted on its own:

| job | image | run |
|---|---|---|
| 1704 | Native | `20261125-usecase-case3-global-native` |
| 1706 | AoT | `20261125-usecase-case3-global-aot` |

Everything else is the qualification's own configuration: 4 threads at
priority 80, 1000 us period, 4096 MiB guest, the retained loop version, the
controller statistics topics, `--guest-console-seconds 600`, the same
map-create holder per image.

## The numbers this arm reports

From `ros2_metrics` and `ros2_statistics.summarize`, without adding anything:

- **control-loop latency distribution** from `controller_manager.total_time`
  (execution_us: samples, median, p99, p999, max) and the observed
  inter-completion intervals;
- **deadline misses**: `observed_execution_over_period` (executions longer
  than the 1000 us period) and the controller's own logged overruns
  (`max_logged_overrun_loop_ms`);
- **state delivery**: reported joint-state rate, max delivery gap, lost
  messages; the returned joint position, so a successful command is not
  mistaken for an applied one;
- **the interfering load's cost**: pgbench TPS and p99 while the loop runs.

## Result: Native (job 1704)

The guest booted, published, ran the 10 s signalled interval and printed
`CASE_REALTIME_END`; no oops and no `BUG:` line. Publication reported
`linked 1` (the 1-entry loop component) and `linked 514` (the 514 functions
it carries).

| quantity | value |
|---|---|
| control-loop execution, samples | 15394 |
| median | 101.052 us |
| p99 | 258.286 us |
| p999 | 3125.599 us |
| max | 4351.906 us |
| executions over the 1000 us period | 20 (0.13 %) |
| the controller's own logged max overrun | 4.878 ms |
| observed inter-completion interval, median | 999.842 us |
| inter-completion p99 / p999 / max | 1311.4 / 4168.0 / 6195.5 us |
| missing attempts / skipped completion intervals | 88 / 69 |
| reported joint-state rate | 664.688 Hz per topic |
| max reported state delivery gap | 6.0 ms |
| reported lost state messages | 1 |
| returned joint position | 1.0 (the commanded value) |
| pgbench TPS / p99 under the loop | 748.83 / 89.117 ms |

Reading: the loop's own work is two orders of magnitude inside its 1000 us
period at the median (101 us), and it exceeds the deadline on 20 of 15394
executions (0.13 %), the longest by 4.35 ms. The observed period is the
requested one to within 0.2 us at the median. The state topic delivers at
664.7 Hz with a 6.0 ms worst gap and 1 lost message out of the run; the
command reaches the joint (position 1.0). The co-running load keeps 748.83
TPS and an 89.1 ms p99, which is the same order as the load without the loop
in this configuration (the qualification's own figures), so the loop is not
free but it is small relative to the 1 ms period.

Image state: both controllers `active`; every other component's rc is 0.
`controller-manager` (which is the loader) exits 1, and its log names why:
six `load object-NNN.o.gz: No such file or directory (-2)` lines, each right
after `libbpf: failed to find BTF for extern '__do_trace_contention_begin.5624'`
- the same missing-extern defect item 21 recorded (CONFIG_LOCK_STAT off, so
that base symbol does not exist). 6 of the 1026 objects of the loop package
therefore did not load; the publication still reported `linked 514`, and the
controllers of the measured loop are active.

## The control arm

To make the Native row deciding, the same run is repeated on the same image
with **nothing published** (job 1722, `20261125-usecase-case3-control-native`).
Its command is job 1704's, character for character, with only the three
publication arguments removed:

| 1704 (candidate) | 1722 (control) |
|---|---|
| `--loop-package .../loop/candidate` | - |
| `--loop-mode shared` | - |
| `--retain-loop-version` | - |

Everything else stays: `--applications /workspaces/store/apps/static`, the
`ros2-statistics` topics, `--pilot-image native`, `--map-create-package
.../case4-map-create-register-abi-20261123/native`, `--guest-console-seconds
600`, the same 10 s signalled interval, the same co-running pgbench and
stress-ng load. `loop_binding` returns None when `loop_package` is unset
(`run.py:40-43`), so no `image-link`, no `ptview`, no text patch runs; the
ROS 2 controllers execute the image's own compiled scheduling/timer code.

The difference between the two rows is therefore exactly "this version
published and running" vs "the image's own code running", which is what the
case-3 claim needs. 1704 is **not** re-run (operator: a cohort that ran once
is not repeated).

## Result: control, nothing published (job 1722)

Same image, same ROS 2 pilot, same co-running pgbench and stress-ng, same
10 s signalled interval; no `--loop-package`, so nothing is published and the
controllers execute the image's own code.

| quantity | Native candidate (1704) | control, nothing published (1722) |
|---|---|---|
| execution samples | 15394 | 13604 |
| median | 101.052 us | 40.691 us |
| p99 | 258.286 us | 703.715 us |
| p999 | 3125.599 us | 4839.354 us |
| max | 4351.906 us | 11030.975 us |
| executions over the 1000 us period | 20 (0.13 %) | 111 (0.82 %) |
| inter-completion median | 999.842 us | 1027.922 us |
| inter-completion p99 / p999 / max | 1311.4 / 4168.0 / 6195.5 us | 7070.8 / 10950.7 / 1144934.4 us |
| missing / skipped attempts | 88 / 69 | 244 / 31 |
| controller's logged max overrun | 4.878 ms | 1921.180 ms |
| reported joint-state rate | 664.688 Hz | 409.227 and 480.661 Hz (two windows) |
| max state delivery gap | 6.0 ms | 336.0 ms |
| returned joint position | 1.0 | 1.0 |
| pgbench TPS / p99 | 748.83 / 89.117 ms | 117.27 / 2164.339 ms |
| host loadavg (1 min) over the run | 6.21-6.96 | 9.86-10.43 |
| `controllers` rc | 0 (both active) | **143**, `controllers.txt` empty |

Two facts about this control must be stated with it, because they decide how
much the row can bear:

1. **The two arms did not see the same host.** The candidate's 14 host samples
   sit at loadavg 1 min 6.21-6.96; the control's 21 samples at 9.86-10.43,
   i.e. the control ran under roughly half again the load. Every one of its
   numbers is worse in the same direction (pgbench 117 vs 749 TPS, state
   delivery 409/481 vs 665 Hz, worst gap 336 vs 6 ms), which is the expected
   effect of the host, not of the publication. So this row is **not** a
   paired comparison and its medians must not be read as a publication cost.
2. **`controllers` rc 143 is the `timeout 12` wrapper, not a control
   failure** (`run.py:426`: `timeout 12 ros2 control list_controllers`). The
   guest itself published nothing, ran the interval and printed
   `CASE_REALTIME_END`; `spawner`, `controller-manager`, `command`,
   `position` all rc 0, the joint reached 1.0, and 20431
   `/controller_manager/statistics/values` messages were captured with closed
   start/end marks. The 12 s service call was simply slower than its wrapper
   under that host load, so `controllers.txt` is empty and the `active` list
   is missing - a diagnostic gap, not a dead controller stack.

What the control therefore establishes, and nothing more:

- with **no publication at all** on this image, the same loop still runs, the
  joint still reaches its commanded 1.0 and the guest completes - so the
  candidate arm's completion is not evidence about the published version by
  itself;
- the candidate's period-compliance (20 of 15394 over period, 0.13 %) and its
  state delivery (664.7 Hz, 6 ms worst gap) are achieved under a *lighter*
  host than this control had, so they are a property of that run, not a proof
  that the published code beats the image's own code;
- deciding that difference needs the two arms on the same host, which is one
  more boot of each and is queued, not inferred from this pair.

## The control arm's named defect (job 1722), and the pair

Job 1722 is the control that failed, and the defect is in the runner, not in
the arm:

- `run.py:426` runs `/bin/busybox timeout 12 ros2 control list_controllers`.
  Under the host load of that window (loadavg 1 min 9.86-10.43) the service
  call did not answer inside 12 s, the wrapper killed it (`rc 143`), and
  `controllers.txt` was left empty. `ros2_metrics` reads the `active` list
  from that file (`run.py:334`), so the arm recorded no active controllers.
- It did **not** lose the dataflow: `spawner`, `controller-manager`,
  `command`, `position` were all 0, the joint reached 1.0, and
  `controller-statistics.jsonl` held 20431 `/controller_manager/statistics/values`
  messages with closed start/end marks. The 224 serial lines and the early
  `CASE_REALTIME_END` are the same host: the whole interval compressed into
  that window's throughput, not a crash.

So the defect is "a 12 s wrapper around a service call that this host can
exceed", and the fix is to call it once more from a window where it answers -
which is what job 1725 is. Per the operator's rule (one run, a second only
for a named bug), 1704 is not re-run and 1725 is the single permitted control
rerun. Job 1726, a second candidate boot, was stopped by the coordinator for
the same rule and is not used.

### The pair: 1704 (candidate) against 1725 (control)

| quantity | 1704, version published | 1725, nothing published |
|---|---|---|
| host loadavg (1 min) over the run | 6.21-6.96 | 7.05-7.60 |
| controller statuses | `controller-manager` 1, rest 0 | all 0 |
| execution samples | 15394 | 18849 |
| median | 101.052 us | 66.472 us |
| p99 | 258.286 us | 873.789 us |
| p999 | 3125.599 us | 2991.608 us |
| max | 4351.906 us | 6538.949 us |
| executions over the 1000 us period | 20 (0.13 %) | 143 (0.76 %) |
| inter-completion median | 999.842 us | 1000.223 us |
| inter-completion p99 / p999 / max | 1311.4 / 4168.0 / 6195.5 us | 3781.7 / 6594.7 / 896456.4 us |
| missing / skipped attempts | 88 / 69 | 2981 / 381 |
| controller's logged max overrun | 4.878 ms | 4.037 ms |
| reported joint-state rate | 664.688 Hz | 818.582 / 892.487 / 902.868 Hz |
| max state delivery gap | 6.0 ms | 8.0 ms |
| returned joint position | 1.0 | 1.0 |
| pgbench TPS / p99 | 748.83 / 89.117 ms | 265.19 / 976.402 ms |

Reading, in the terms the numbers support:

- **Period compliance is the deciding axis, and it favors the published
  version**: 20 of 15394 executions exceed the 1000 us period on the
  candidate (0.13 %), 143 of 18849 on the control (0.76 %) - seven times the
  relative rate - and the candidate's completion interval stays inside
  1.31 ms at p99 and 6.20 ms at its worst, against 3.78 ms and 896 ms on the
  control. Both arms deliver the joint command (position 1.0) and both log a
  comparable worst overrun (~4-5 ms), so the difference is in the tail shape,
  not in a controller stall on one side.
- **The control is oddly faster at the median** (66 us vs 101 us) and its
  job-state topic reports higher rates (819-903 Hz vs 665 Hz). Its window
  ran under more load (7.05-7.60 vs 6.21-6.96), so this is not a clean
  "publishing costs 35 us" statement either.
- **The pair is not load-matched.** The candidate had the lighter host. Every
  reading that favors the candidate is therefore consistent with both "the
  published version schedules better" and "the candidate had an easier host",
  and this pair cannot separate them. What it does rule out is the opposite
  claim: nothing in the pair shows the published version missing its deadline
  more often than the image's own code.

The six missing-extern objects (`CONFIG_LOCK_STAT` off) are a named limit of
both arms: 6 of the 1026 loop-package objects did not load, publication still
reported `linked 514`, and both arms' measured loop uses the loaded set.

## (superseded) A clean control, and the pair being formed (job 1725, then 1726)

Job 1725 is the first control boot with no wrapper failure: `controllers` rc 0,
`controller-manager` 0, `spawner` 0, both controllers registered, the joint at
1.0, start/end marks closed, and 18849 samples in a 25.3 s window. Host load 1
min over the run 7.05-7.60.

| quantity | 1725 (control, clean) |
|---|---|
| execution samples | 18849 |
| median | 66.472 us |
| p99 | 873.789 us |
| max | 6538.949 us |
| executions over the 1000 us period | 143 |
| pgbench TPS / p99 | 265.19 / 976.402 ms |

1725 alone is still not a pair with 1704 (load 6.21-6.96 vs 7.05-7.60, and a
different boot). Job 1726 is the candidate command again on
`20261125-usecase-case3-pair2-native`, launched into the same slot; the pair is
1726 against a control boot taken in the same window, which is submitted once
1726's host samples show which load it saw.

## Result: AoT (job 1706)

The AoT arm booted, published (`linked 1`, `linked 514`, the same six
missing-extern objects) and printed `CASE_REALTIME_END`; no oops. It is not
the same run quality, and the difference is in the image, not in the loop:

| quantity | Native (1704) | AoT (1706) |
|---|---|---|
| execution samples | 15394 | 12806 |
| median | 101.052 us | 61.011 us |
| p99 | 258.286 us | 357.307 us |
| p999 | 3125.599 us | 4058.624 us |
| max | 4351.906 us | 21283.116 us |
| executions over 1000 us | 20 | 45 |
| controller's logged max overrun | 4.878 ms | 2367.886 ms |
| inter-completion median | 999.842 us | 1000.381 us |
| inter-completion p99 / p999 / max | 1311.4 / 4168.0 / 6195.5 us | 7695.7 / 62014.9 / 1009787.8 us |
| missing / skipped attempts | 88 / 69 | 1840 / 123 |
| statistics publish buffer-full errors | 0 | 927 |
| reported state rate | 664.688 Hz | 399.826 and 427.951 Hz |
| max state delivery gap | 6.0 ms | 156.0 ms |
| returned joint position | 1.0 | 0.0 |
| pgbench TPS / p99 | 748.83 / 89.117 ms | 140.45 / 1231.152 ms |
| controllers rc / active set | 0 / both active | 1 / none |

The AoT run's controller set is empty because `controllers` (the spawner of
the two controllers) exited 1 with

```
Failed to create publisher: rcl node's context is invalid, at ./src/rcl/node.c:401
```

so `forward_position_controller` and `joint_state_broadcaster` were never
registered, the joint never moved (position 0.0), and the statistics that do
exist come from a controller manager whose node context had already been
invalidated - hence the 927 buffer-full publish failures, the 1840 missed
attempts and the 1.01 s worst completion interval. The pgbench cost in the
same window (140.45 TPS, 1231 ms p99, against Native's 748.83 / 89.1 ms) is
consistent with the guest spending its time in that failure, so it is not
evidence about the loop.

**Reading.** The AoT arm is a working publication with a failed controller
stack: it proves the loop package publishes and the guest reaches the end
marker under the AoT image, and it does not produce a control-loop number
comparable with Native's. The Native row is the case-3 number on the frozen
image; the AoT row is recorded with its defect named.

## Limit

The scoped form (`--loop-mode process`, one ROS 2 node tree under the
published rule) is where the deciding per-task number would come from, and on
this image it is blocked by the view defect above: any publication that
attaches to a task creates a view before the workload can be measured, and the
first bound syscall of the pilot faults. That is recorded as a limit of this
result, not as a working arm.

## The scoped form on this image: blocked, with the reason named

The coordinator's second question was whether the number can be had in the
scoped form (`--loop-mode process`, the pilot's own node tree under the
published rule; or `--loop-mode workloads`, one cgroup). Both publish in a
shape that creates a per-task view:

- `process` adds `--process-tree $$` (`run.py:64-68`), `image-link` takes
  the task-rule path, and that path is `ebpfos_rule_bind_view` ->
  `ebpfos_ptview_bind` (`kernel/kernel/ebpfos/rule_tasks.c:62`,
  `kernel/kernel/ebpfos/kernel_rule.c:230`).
- `workloads` adds `--cgroup`, `image-link` takes
  `rt_cgroup_rule_create` (`runtime/link/image_link.c:1025`), and the crash
  traces of r9/r10 carry the same `task_rule_resolve` frames.

`ebpfos_ptview_bind` (`kernel/kernel/ebpfos/ptview.c:312`) drains lazy
borrowers only when `next && !old`; a rebind frees page-table copies a lazy
CPU may still be walking, and the next user-space page fault on that CPU oopses
in `__rmqueue_pcplist` with `copy_table <- ebpfos_ptview_bind <-
ebpfos_rule_bind_view <- task_rule_resolve` (`case3-rebind-diagnosis.md`).
The fix is the kernel patch on branch `ptview-lazy-drain-20261125`, and a
kernel patch takes effect only through a rebuild, which this delivery does not
have.

No binding path on this image publishes to a task or a cgroup without creating
a view. `runtime/link/image_link.c:1008-1035` is the whole choice:

```
if (cgroup || process_scope || object_scope) {
  link = object_scope ? rt_object_rule_create(...)
       : process_scope ? rt_process_rule_create(...)
       :                 rt_cgroup_rule_create(...);
} else {
  link = rt_entry_objects_link(&objects);
}
```

The first three all go through the kernel-rule path (and therefore through
`ebpfos_rule_bind_view`); only `rt_entry_objects_link` is global. So the
scoped number is blocked on the frozen image, and the global arm above is what
it supports.
