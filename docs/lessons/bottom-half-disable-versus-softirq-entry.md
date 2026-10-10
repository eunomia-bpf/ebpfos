# Bottom-half disable does not mean that a softirq callback is running

The legacy softirq predicate includes both disabled bottom halves and actual
softirq processing. It cannot alone describe a compiled entry's context.

On 2026-10-10 PX3's
[native softirq prototype](../../experiments/proto/softirq-entry-deferral/README.md)
ran 128 trials in one four-vCPU KVM guest. A pinned hard timer scheduled a
tasklet on the reader's CPU and acknowledged that queue operation. A reader
holding one or two `local_bh_disable()` scopes had `in_softirq()=1`, but
`in_serving_softirq()=0`, `in_task()=1`, context level zero and IRQs enabled.
Every actual tasklet callback had serving-softirq state, `in_task()=0`,
level one and IRQs enabled. Thus IRQ state and the legacy softirq bit also
coincided across these two different contexts.

All 64 bottom-half-disabled trials received the timer's acknowledgment while
the tasklet remained pending and had executed zero times. Ending the inner
scope in 32 nested controls left it pending under the outer scope. All 64
deferred tasklets ran when the outer scope ended. Preemption disable alone allowed
all 32 tasklets to run inside the reader's scope. In 32 IRQ-disabled
controls the timer itself stayed undelivered until IRQ restoration. All 128
timers had real hardirq state; one additionally inherited serving-softirq
state. Each timer and tasklet was joined before the next trial.

The frozen source uses `SOFTIRQ_DISABLE_OFFSET = 2 * SOFTIRQ_OFFSET` for
each bottom-half disable. `in_serving_softirq()` selects the serving bit;
the deprecated `in_softirq()` accepts any softirq count. This explains the
reader counts 513/1,025, including one fixture preemption disable, versus
the tasklet counts 257/258. `tasklet_schedule()` queues the callback and
raises the softirq; it does not join its execution.
[Predicates](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/include/linux/preempt.h),
[disable API](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/include/linux/bottom_half.h),
[queue and dispatch](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/kernel/softirq.c).

Preserve source nesting, entry predicates and synchronization when compiling
these paths. Collapsing them into one exclusive “interrupt context” loses
the observed task/softirq distinction; treating the enqueue acknowledgment
as callback completion loses its pending invocation. The source's full
callback join remains necessary where its owner uses it. This supplements
[hardirq nesting](hardirq-nests-over-softirq.md) and
[CPU pinning versus exclusion](percpu-pinning-versus-exclusion.md), under
[design P4/P7](../design.md), without adding a verifier rule or product path.

Raw: `results/px3-softirq-entry-deferral-20261010-01/`; the linked README and
adjacent [675-row CSV](../../experiments/proto/softirq-entry-deferral/measurements.csv)
retain every case/context, successful guest exit and a clock-watchdog timeout.
The original archive checksum passes and all raw is retained. This native
diagnostic invokes no BPF compiler/verifier/JIT and establishes no general
softirq latency, PREEMPT_RT result or component retirement proof. The paced
hold durations are fixture timing. [AGENTS.md](../../AGENTS.md) owns evidence.
