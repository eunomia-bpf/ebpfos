# CPU pinning does not exclude another task or a hard interrupt

A per-CPU pointer can keep its current-CPU meaning while another execution
on that CPU changes its contents. CPU identity does not supply exclusivity.

The [October26 protocol-loop candidate/CSVs](../archive/experiments/u-imports/protocol-loops-20261026/analysis.md) exposes the complementary test-driver trap. A forked updater inherits the parent's CPU0 affinity. Moving it to CPU1 only inside the child cannot help if the parent first enters a non-preemptible BPF loop on CPU0: the child never gets its initial run. The verifier's expected verdicts appear before execution stalls. Moving the runnable child to CPU1 from the parent before BPF starts repairs the driver; three BPF loops and three separate native loops then observe the producer and return the expected values. The source loop gains no counter, timeout or check. These bounded synthetic controls establish neither a general scheduling proof nor Linux protocol equivalence.

## What happened

On 2026-10-10 the
[native per-CPU context prototype](../../experiments/proto/archive/native-abi/percpu-context-exclusion/analysis.md)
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
entry IRQ, preemption and migration state was restored in every trial. [6230c1b8](https://github.com/eunomia-bpf/ebpfos/commit/6230c1b8) publishes the measured control and extract. The guest was native Linux 7.1.8 #63 with lazy dynamic preemption, GCC 13.3.0/GNU ld 2.42, four vCPUs and 512 MiB; no BPF compiler or verifier ran. [Identity and complete cases](../../experiments/proto/archive/native-abi/percpu-context-exclusion/analysis.md).

## Root cause

The pinned Linux source explains the distinction: `__migrate_disable()`
uses a temporary preemption guard to update task/runqueue migration state;
it does not leave the caller's preemption count incremented. These effects
are separate from `preempt_disable()` and interrupt masking. A compiler
that turns CPU pinning into an exclusive per-CPU borrow would invent a
property absent from the source and contradicted by the task control.
Replacing it with preemption or IRQ disable would change scheduling or
interrupt behavior. Preserve the source's actual scopes and locks instead.
[Source](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/include/linux/sched.h),
[design P4/P7](../../docs/design.md), [per-CPU idiom](../history/idioms/per-cpu-pointers.md).

## Options and trade-offs

Treating migration disable as an exclusive borrow is simple but contradicts the observed task writes. Replacing it with preemption disable would prevent voluntary scheduling in that scope, while still admitting hard interrupts; also disabling IRQs would change interrupt latency and still establish no NMI or remote-writer exclusion. Neither substitution preserves the source operation. Retaining separate CPU identity, nesting and synchronization effects costs compiler/context analysis but fits Linux fidelity and design P4/P7. The stock verifier's pointer representation remains a separate obligation, not something these native scopes grant. The paced timings measure no BPF performance benefit. [Native controls and limits](../../experiments/proto/archive/native-abi/percpu-context-exclusion/analysis.md).

## Decision and rule location

Preserve the source's actual migration, preemption, interrupt and synchronization effects under [design P4/P7](../../docs/design.md) and the [per-CPU idiom](../history/idioms/per-cpu-pointers.md). No product lowering or verifier rule was changed by this native control.

## Notice it early

Ask separately which CPU a pointer names, whether the task may sleep, which local entries can interrupt it, and which writers share its slot. Compare migration-disabled sleeping, preemption-disabled task and hard-timer cases before claiming exclusivity. These controls observed all three distinctions; NMI, remote writes and PREEMPT_RT remain untested. [Matrix](../../experiments/proto/archive/native-abi/percpu-context-exclusion/analysis.md).

## Related lessons

This extends the [migration lesson](percpu-pointer-cpu-identity.md): even
when the selected CPU remains correct, stable value and exclusive access
need their own source synchronization. This diagnostic supplies no BPF
admission, NMI or remote-writer exclusion, PREEMPT_RT result or general
scheduling proof. Recorded hold times include deliberate waits; the guest's
clock-watchdog timeout is preserved rather than used as a latency claim.

Raw: `results/px3-percpu-context-exclusion-20261010-01/`; the linked README
and adjacent [325-row CSV](../../experiments/proto/archive/native-abi/percpu-context-exclusion/measurements.csv)
retain all cases, the watchdog notice, zero guest exit and the original host
archive failure. Exact shutdown-notice removal recovered a separately saved,
checksum-valid archive of the same run. No raw was deleted and no guest was
rerun. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence; no product path changed.

[Bottom-half masking versus entry](bottom-half-disable-versus-softirq-entry.md), [actual CPU instance arrays](percpu-instance-arrays.md), [inherited protection and local unlock](inherited-protection-and-local-unlock.md).
