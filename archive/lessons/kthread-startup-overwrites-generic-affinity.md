# A generic affinity request can be overwritten at kernel thread startup

A successful affinity setter on a newly created kernel thread need not
survive the wrapper's first wake-up. This caused a native interrupt fixture
to move CPUs between trials despite requesting CPU 1 before wake-up.

## What happened

On 2026-10-10, [6203ece5](https://github.com/eunomia-bpf/ebpfos/commit/6203ece5fe61e56b58768968f4cecb182d2e1cc7) published the initial migration and the separate bound-worker repeat.

The initial [STI control](../../experiments/proto/archive/native-abi/sti-interrupt-delay/analysis.md)
called `set_cpus_allowed_ptr(worker, cpumask_of(1))` after `kthread_create`
and before `wake_up_process`. In the actual four-vCPU KVM run, 169 cases ran
on CPU 1, then mode 2 trial 41 and the remaining 87 ran on CPU 2. Task and
callback CPUs agreed in every preemption-disabled trial. The guest reported
zero failures because it checked only within-trial CPU agreement; the CSV
audit exposed the missing CPU-1 assumption.

Raw `results/px3-sti-interrupt-delay-20261010-01/` retains the initial source,
module, logs and disassembly. The final source calls `kthread_bind(worker, 1)`
before the first wake-up and checks CPU 1 in each trial. Its rerun
`results/px3-sti-interrupt-delay-20261010-02/` completed all 256 cases on CPU 1
with matching callback CPUs and the same interrupt-order results. Both guests
exited zero. The [520-row CSV](../../experiments/proto/archive/native-abi/sti-interrupt-delay/measurements.csv)
retains the original CPU transition and the corrected run; the README
analyzes both compressed raw directories. No kernel or product code changed.

## Root cause

The image-revision [kernel/kthread.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/kernel/kthread.c)
sets `started` after the first wake, then applies default node/housekeeping
affinity unless `PF_NO_SETAFFINITY` or a preferred affinity suppresses it.
That path calls `set_cpus_allowed_ptr` again before the worker function.
`kthread_bind` waits for the just-created thread to be inactive, forces its
CPU mask and sets `PF_NO_SETAFFINITY`. The ordinary setter does not establish
that startup binding state. Source inspection explains the migration; no
scheduler trace independently recorded the exact reset event.

## Options and trade-offs

Pre-wake `kthread_bind` expresses a fixed-CPU worker and prevents this default
startup reset. Preferred affinity expresses a different scheduling policy.
A generic affinity request alone is insufficient at this startup point in
the tested revision. Recording only callback/task agreement protects one
trial's CPU-local observations but cannot support a whole-run CPU-1 claim.
The added explicit CPU check catches the observed fixture defect; it is no
product admission gate. Binding overhead and CPU-hotplug behavior were not
measured.

Preserving Linux's actual wrapper/startup policy matters under [Design P4/P7](../../docs/design.md): an intended mask cannot replace observed execution context. The explicit fixed-CPU check costs small fixture effort and catches this observed defect; stock pointer/context obligations and compiled-kernel admission remain unchanged. The control measures no affinity performance or hotplug guarantee.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns the distinction between
observed CPUs and intended setup. The prototype's final carrier uses the
kernel's pre-wake binding API. No general scheduling rule, compiler fix or
verifier extension is introduced. Earlier controls that recorded CPU 1
remain observations of those runs; the reused generic setter never supplied
a universal pinning guarantee.

## Notice it early

Record the worker CPU in every measured scope and the callback CPU before
claiming a pinned run. Preemption disable prevents within-scope migration;
it does not preserve affinity between scopes or prevent later startup
policy from changing a requested mask. Retain the initial source and CPU
rows when repairing the carrier, as this control does.

## Related lessons

[Per-CPU context exclusion](percpu-pinning-versus-exclusion.md),
[STI delay](sti-delay-versus-enabled-if.md).
