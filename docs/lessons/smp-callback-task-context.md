# A remote SMP callback ran with IRQs disabled outside hard interrupt context

The first real KVM run of the [TLB transition prototype](../../experiments/proto/nofault-tlb-transitions/README.md)
completed 1,152 native load/store observations and 1,152 compiled reads on
four CPUs. All memory/status, per-call IRQ/preemption/RCU/page-fault boundary
checks passed, but its controller reported two failures. It inferred that
every observation on CPU 1–3 must satisfy `in_hardirq()`.

Two CPU-3 observations, at page-fault counts 0 and 2, had IRQs disabled and
`in_hardirq()` false. They came from one `smp_call_function_single` callback
that performs both count phases. There were 864 remote observations, of
which 862 were hard interrupts. The raw label `remote_ipi_calls=862` actually
counted hard-interrupt observations; it did not count remote API deliveries.
The failure verdict is retained as `failures=2`, guest exit 1.

## Source explanation and decision

[Linux SMP](../../kernel/kernel/smp.c)'s `flush_smp_call_function_queue` is
explicitly callable from task context, including idle and migration threads.
It saves/disables IRQs before draining callbacks. The
[idle loop](../../kernel/kernel/sched/idle.c) calls it after leaving polling;
an idle CPU can service queued work without a hard IPI. This source path
explains the observed allowed context; the run did not capture a stack trace
that identifies the precise draining caller.

The corrected controller records actual hard-interrupt counts independently
of remote delivery counts and still requires all requested calls, IRQ-disabled
entry and preserved state. Its KVM rerun had 864 remote observations, all hard
in that particular run, and passed. No execution rules were relaxed: the
removed assertion was an incorrect fixture assumption, not a source safety
property. The callback remains fast and nonblocking in either entry context.

## Trade-offs, evidence and rule location

The remote API specifies the destination CPU and completion, but does not
uniquely select task versus hard interrupt context. A component entered by
this callback must honor both legal paths and their actual inherited state.
Forcing an IPI-only carrier would simplify a narrower test while excluding
the source API's idle-drain behavior. Observing `in_hardirq`, IRQ state and
context counters exposes the distinction without inventing a runtime check
for product admission.

Raw: `results/px3-nofault-tlb-transitions-20261010-01/` (original failure) and
`results/px3-nofault-tlb-transitions-20261010-02/` (corrected pass). The prototype
README analyzes both and its neighboring [CSV](../../experiments/proto/nofault-tlb-transitions/measurements.csv)
retains the CPU-3 cells, all counts and final verdicts. [Design P7](../design.md)
owns entry context and [AGENTS.md](../../AGENTS.md) owns honest failed-run scope.
Do not classify entry solely by the registration API's name or target CPU.
