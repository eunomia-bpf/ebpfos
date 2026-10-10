# User thread join did not establish kernel exit quiescence

A completed user thread join is a different boundary from the kernel task's
final exit. It cannot by itself establish that a component used by the exit
path has no remaining execution.

## What happened

On 2026-10-10 [e311d4ee](https://github.com/eunomia-bpf/ebpfos/commit/e311d4ee8)
published the actual sleeping-poll control and separate post-join samples.
The [producer assessment](../../experiments/proto/pipe-poll-merge-wait/analysis.md)
retains the successful poll oracle independently of the exit-boundary question.


The [native poll-wait prototype](../../experiments/proto/pipe-poll-merge-wait/analysis.md)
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
[Design P5 Safety](../design.md#safety), with verifier semantics unchanged;
no latency bound or product retirement implementation is measured.

## Decision and rule location

[Design Safety](../design.md#safety) owns whole-call quiescence and effect
retirement. Keep user completion, registration removal, task exit and code
retirement separate. This prototype introduces no admission gate or fix.

## Notice it early

Test a completion boundary against the functions still used by the source exit
path, not only the returned method. Inference from the recorded `mm_release`
ordering: a replacement that also covers exit cleanup needs a stronger source
synchronization argument than this user join. The sampled task fields guide
the next control but do not supply that argument; the producer leaves final
exit versus a grace period as a future comparison.
[Measured source ordering and limits](../../experiments/proto/pipe-poll-merge-wait/analysis.md).


After joining a user caller, retain the native task structure long enough
to inspect the intended kernel boundary. Record what the join actually
completed and which callbacks are absent; do not promote a status field
to a proof of stack quiescence. [Complete measured cases](../../experiments/proto/pipe-poll-merge-wait/measurements.csv).

## Related lessons

[Publication versus retirement](px1-rcu-publication-retirement.md),
[registration wake gaps](px1-wait-rebind-wakeup-gap.md),
[pipe readiness](px1-pipe-poll-slot-readiness.md).
