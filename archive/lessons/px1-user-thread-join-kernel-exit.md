# User thread join did not establish kernel exit quiescence

A completed user thread join is a different boundary from the kernel task's
final exit. It cannot by itself establish that a component used by the exit
path has no remaining execution.

## What happened

On 2026-10-10 [e311d4ee](https://github.com/eunomia-bpf/ebpfos/commit/e311d4ee8)
published the actual sleeping-poll control and separate post-join samples.
The [producer assessment](../../experiments/proto/archive/process-versions/pipe-poll-merge-wait/analysis.md)
retains the successful poll oracle independently of the exit-boundary question.


The [native poll-wait prototype](../../experiments/proto/archive/process-versions/pipe-poll-merge-wait/analysis.md)
joined a C++ thread after its one poll call returned writable. The wait
registration was absent in all 24 post-join snapshots, but four sampled the
retained task's `on_cpu` field as 1: three with `__state=128`, one with
`__state=0`. The other twenty sampled state 128 and `on_cpu=0`. Raw
`results/px1-pipe-poll-merge-wait-20261010a/`, its 31-record CSV and analysis
retain all samples and the separate successful poll/history result.

The actual image is native Linux 7.1.8-00269-gb809cfaaf37b-dirty #63,
GCC/G++ 13.3, QEMU 8.2.2 four-vCPU KVM. Kernel clock notices remain.
Code is resident; no component is retired or compiled to eBPF.

## Root cause

In [mm_release](../../kernel/kernel/fork.c), native task exit clears and
futex-wakes `clear_child_tid`. [do_exit](../../kernel/kernel/exit.c) calls
`exit_mm` before later cleanup and final `do_task_dead`. Thus a user
completion notification can precede the end of kernel task exit. This is
a source explanation, not a trace of the join library's precise wake.

The observer holds a task reference, so the sampled structure stays live.
`state` and `on_cpu` are separate `READ_ONCE` readings, not an atomic frozen
snapshot or an instruction trace. They show that the user join did not
establish the stronger observable boundary; they do not locate execution
or prove that the already returned poll method still runs. Nor does one
off-CPU reading establish permanent exit or absence of every future callback.

## Options and trade-offs

Using a user join as a kernel-code retirement barrier is cheap but supplies
no source argument for the remaining exit path. Retaining the old code until
the appropriate source quiescent boundary costs waiting and version memory.
Task-state observations can help diagnose that boundary but cannot replace
a synchronization argument over the functions and holders being retired.
Kernel-native joins and RCU reader classes have their own contracts; this
control does not compare or prove them. These obligations belong to
[Design P5 Safety](../../docs/design.md#safety), with verifier semantics unchanged;
no latency bound or product retirement implementation is measured.

## Decision and rule location

[Design Safety](../../docs/design.md#safety) owns whole-call quiescence and effect
retirement. Keep user completion, registration removal, task exit and code
retirement separate. This prototype introduces no admission gate or fix.

## Notice it early

Test a completion boundary against the functions still used by the source exit
path, not only the returned method. Inference from the recorded `mm_release`
ordering: a replacement that also covers exit cleanup needs a stronger source
synchronization argument than this user join. The sampled task fields guide
the next control but do not supply that argument; the producer leaves final
exit versus a grace period as a future comparison.
[Measured source ordering and limits](../../experiments/proto/archive/process-versions/pipe-poll-merge-wait/analysis.md).


After joining a user caller, retain the native task structure long enough
to inspect the intended kernel boundary. Record what the join actually
completed and which callbacks are absent; do not promote a status field
to a proof of stack quiescence. [Complete measured cases](../../experiments/proto/archive/process-versions/pipe-poll-merge-wait/measurements.csv).

## Related lessons

[Publication versus retirement](px1-rcu-publication-retirement.md),
[registration wake gaps](px1-wait-rebind-wakeup-gap.md),
[pipe readiness](px1-pipe-poll-slot-readiness.md).

## Controlled exit release and ordinary RCU

The [exit-release follow-up](../../experiments/proto/archive/runtime/user-join-exit-release/analysis.md)
makes the remaining execution concrete. A worker unshares its file table,
opens a native test file and returns without closing it. Its actual final
file-release callback either returns immediately or sleeps on a private
wait queue. In the corrected four-vCPU KVM guest, all 24 cases pass:
12 paused callbacks remain asleep with the same entry and function after
user join, an ordinary `synchronize_rcu()` and a 3/20 ms hold. They run in
the exiting worker with NULL `mm`, `PF_EXITING` and RCU read nesting zero.
Nine post-join snapshot timestamps precede the callback's later start
timestamp; this establishes later invocation independently of task-state
sampling. User join and an ordinary grace period do not drain this callback.

After opening the gate, the observer reads irrevocable `TASK_DEAD` first,
then acquires `on_cpu=0`, and runs a second grace period. The native source
sets `TASK_DEAD` before the worker's final schedule, and `finish_task`
releases `on_cpu`. That boundary establishes that this worker cannot
resume its exit-release frame. The next CPU can still perform scheduler
cleanup after clearing `on_cpu`; queued callbacks and other holders require
their own drain. A callback's return marker immediately before its C
return is also insufficient on its own. No code is retired in this control.

The first guest also passed 24 numerical checks, but post-run source review
caught the observer acquiring `on_cpu` before reading state. That order can
combine a pre-execution zero with a later dead state. Its terminal-boundary
interpretation is withdrawn; no executed assertion failure is claimed.
The corrective guest changes only those reads and their comment. Keep
source-order reasoning separate from passing sampled values, and preserve
the original diagnostic alongside the corrected execution.

Raw `results/px1-user-join-exit-release-20261010a/` and
`results/px1-user-join-exit-release-20261010b/` retain both consoles,
first source and scope withdrawal. The adjacent
[57-record CSV](../../experiments/proto/archive/runtime/user-join-exit-release/measurements.csv)
covers all 48 cases, both grace periods, exact console repairs and the
withdrawn observation order. Actual native Linux/toolchain identities and
clock notices remain in the analysis. Paused join-to-return-marker samples
span 11.13–143.00 ms including deliberate holds and grace-period work;
they are not a runtime latency bound. This recurrence adds no new rule or
admission claim: [Design Safety](../../docs/design.md#safety) still owns retirement.

## A kernel drain-thread join has its own function boundary

The [timer/work drain control](../../experiments/proto/archive/runtime/timer-queued-work-drain/analysis.md)
joins a real kernel thread with `kthread_stop` after its `cancel_work_sync`
or `flush_work` call completes. All 16 drains pass; the function and API
completion contracts are retained independently of subsequent task exit.
With explicit task references held, 13 immediate post-join snapshots read
`(state=0,on_cpu=1)` and three read `(128,0)`. After a 3/20 ms observation
window, all 16 read `(128,0)`. These separate field readings locate no
instruction and do not imply that the already returned drain function runs.

Native `kthread` calls `threadfn` before `kthread_exit`; its exit completion
uses `vfork_done`, which the earlier exit-mm path can signal before final
switch-out. A join's useful function contract must not be promoted to a
retirement boundary for every component in later kernel exit. Raw
`results/px1-timer-queued-work-drain-20261010a/` and the
[24-record CSV](../../experiments/proto/archive/runtime/timer-queued-work-drain/measurements.csv)
preserve all observations alongside successful timer/work shutdown. Code
is native and resident; no retired callback or general exit proof is claimed.

The [2026-10-11 consumed-prefix control](../../experiments/proto/archive/runtime/work-prefix-cancel/analysis.md)
adds 24 referenced native drain-thread observations. Immediately after
`kthread_stop`, separate state/CPU samples are `(0,1)` in fourteen cases,
`(128,0)` in eight and `(128,1)` in two. After a 3/20 ms window, all are
`(128,0)`. Its 35-record CSV retains each sample and the distinct passing
pipe-history/work-join result. Raw
`results/px1-work-prefix-cancel-20261011b/` remains compressed. As in the
preceding kthread control, the source join settles the thread function, not
every later exit frame; these samples are not atomic snapshots or proof
that a returned component body still runs. No code was retired.

The [October19 shared tracefs workload/CSVs](../../experiments/v-verifier/ENTRY-DOMAINS-20261019/analysis.md) repeats the boundary distinction through a public Linux API. Its initial native and zero-active windows fail an immediate post-wait PID-membership check. trace_event_follow_fork registers removal on sched_process_free,not sched_process_exit;that task-free callback follows RCU retirement. Keep the selected child alive through a FIFO while checking inherited membership,then wait for that child’s observable removal after joining. Polling sleep children have their own membership,so inspect the selected parent/child pair rather than assuming the entire list contains one PID. The fixed workload is frozen before both arms;its finite observer deadline is not a kernel completion bound or retirement proof. Initial failures remain setup evidence,not a compiled differential.
