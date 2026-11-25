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
co-running load (pgbench plus stress-ng), differing only in the image:

| job | image | run |
|---|---|---|
| 1704 | Native | `20261125-usecase-case3-global-native` |
| 1705 | AoT | `20261125-usecase-case3-global-aot` |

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

## Limit

The scoped form (`--loop-mode process`, one ROS 2 node tree under the
published rule) is where the deciding per-task number would come from, and on
this image it is blocked by the view defect above: any publication that
attaches to a task creates a view before the workload can be measured, and the
first bound syscall of the pilot faults. That is recorded as a limit of this
result, not as a working arm.