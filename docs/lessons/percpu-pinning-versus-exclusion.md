# CPU pinning does not exclude another task or a hard interrupt

A per-CPU pointer can keep its current-CPU meaning while another execution
on that CPU changes its contents. CPU identity does not supply exclusivity.

On 2026-10-10 the
[native per-CPU context prototype](../../experiments/proto/percpu-context-exclusion/README.md)
ran 320 trials in a four-vCPU KVM guest. A reader selected CPU 1's original
per-CPU slot and retained the pointer while a second task or hard hrtimer
wrote the same slot. Every saved pointer equaled a fresh selection at the
guarded end and every final value reflected the writer.

In all 64 migration-disabled task trials the reader voluntarily slept once.
The same-CPU writer observed its blocked state and changed the slot before
the scope ended. The reader allowed CPUs 1 and 2 but remained on CPU 1;
preemption count stayed zero and migration count one. In the 64
preemption-disabled task controls, the writer changed the value only after
preemption was enabled.

Hard timers changed the slot inside both migration-disabled and
preemption-disabled scopes, 64 times each. In 64 IRQ-disabled controls the
armed timer had not written at the snapshot after a deliberate 3 ms hold;
it wrote after IRQ restoration while preemption was still disabled. All
192 callbacks recorded real hardirq state with IRQs disabled. The reader's
entry IRQ, preemption and migration state was restored in every trial.

The pinned Linux source explains the distinction: `__migrate_disable()`
uses a temporary preemption guard to update task/runqueue migration state;
it does not leave the caller's preemption count incremented. These effects
are separate from `preempt_disable()` and interrupt masking. A compiler
that turns CPU pinning into an exclusive per-CPU borrow would invent a
property absent from the source and contradicted by the task control.
Replacing it with preemption or IRQ disable would change scheduling or
interrupt behavior. Preserve the source's actual scopes and locks instead.
[Source](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/include/linux/sched.h),
[design P4/P7](../design.md), [per-CPU idiom](../idioms/per-cpu-pointers.md).

This extends the [migration lesson](percpu-pointer-cpu-identity.md): even
when the selected CPU remains correct, stable value and exclusive access
need their own source synchronization. This diagnostic supplies no BPF
admission, NMI or remote-writer exclusion, PREEMPT_RT result or general
scheduling proof. Recorded hold times include deliberate waits; the guest's
clock-watchdog timeout is preserved rather than used as a latency claim.

Raw: `results/px3-percpu-context-exclusion-20261010-01/`; the linked README
and adjacent [325-row CSV](../../experiments/proto/percpu-context-exclusion/measurements.csv)
retain all cases, the watchdog notice, zero guest exit and the original host
archive failure. Exact shutdown-notice removal recovered a separately saved,
checksum-valid archive of the same run. No raw was deleted and no guest was
rerun. [AGENTS.md](../../AGENTS.md) owns evidence; no product path changed.
