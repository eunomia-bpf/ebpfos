# A remote SMP callback ran with IRQs disabled outside hard interrupt context

A remote callback API does not uniquely determine the entry's task-versus-hard-interrupt context. Inferring hard interrupt state from the target CPU can make a correct Linux run fail a fixture assertion and obscure the actual inherited state a compiled entry must preserve.

## What happened

On 2026-10-10 [3a10af08](https://github.com/eunomia-bpf/ebpfos/commit/3a10af08) published the original failed run and corrected control.
The first real KVM run of the [TLB transition prototype](../experiments/proto/archive/native-abi/nofault-tlb-transitions/README.md)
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

The runs use Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63/GCC 13.3/GNU ld 2.42 and Clang 18.1.3/BPF v3. The admitted reader remains 149 BPF instructions/671 JIT bytes in both attempts. These native-carried entries establish no compiled SMP dispatch implementation.

## Root cause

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

## Options and trade-offs

The remote API specifies the destination CPU and completion, but does not
uniquely select task versus hard interrupt context. A component entered by
this callback must honor both legal paths and their actual inherited state.
Forcing an IPI-only carrier would simplify a narrower test while excluding
the source API's idle-drain behavior. Observing `in_hardirq`, IRQ state and
context counters exposes the distinction without inventing a runtime check
for product admission.

Retaining the erroneous assertion costs no analysis and misclassifies two valid observations. Recording actual context separately from remote-delivery counts costs small fixture effort and preserves the source API's legal paths. An IPI-only carrier could measure hard entry more narrowly but would not cover idle/task draining. Both legitimate paths require the callback's nonblocking contract and inherited IRQ state; neither permits weakening stock context rules. This fits [Design P4/P7](../../docs/design.md). No callback latency or dispatch performance comparison was measured, and the source explanation does not identify the exact draining caller without a captured stack.

## Decision and rule location

Raw: `results/px3-nofault-tlb-transitions-20261010-01/` (original failure) and
`results/px3-nofault-tlb-transitions-20261010-02/` (corrected pass). The prototype
README analyzes both and its neighboring [CSV](../experiments/proto/archive/native-abi/nofault-tlb-transitions/measurements.csv)
retains the CPU-3 cells, all counts and final verdicts. [Design P7](../../docs/design.md)
owns entry context and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failed-run scope.
Do not classify entry solely by the registration API's name or target CPU.

## Notice it early

Compare actual hard-interrupt nesting, IRQ state and per-call boundary counters at the entry. Separate observation counts from API callback deliveries: each callback here makes two observations. Inspect Linux's allowed task-drain paths before making the target CPU or an API name a safety assertion.

## Related lessons

[Mapping transitions](nofault-mapping-transitions.md), [hard interrupt fault recovery](hard-interrupt-load-fixup.md), [inherited protection](inherited-protection-and-local-unlock.md), [page-fault-disable inheritance](pagefault-disable-inheritance.md), [native entry context](raw-tracepoint-rcu-entry-depth.md).


## Trace callback identities precede settled link IDs, 2026-10-16

The [SC source constraints](../archive/experiments/sc-static-calls/ENCODED-REFERENCES-20261016-context-constraints.csv) rule out treating BPF link-ID lookup as a complete callback-context transport:Linux registers the probe before settling its initially zero link ID,and `bpf_link_by_id` takes a BH-protected spinlock. Source inspection supplies neither a universal interrupt/NMI contract nor lifetime for an erased pointer. No lookup adapter was implemented or executed;the38 trace callbacks retain their context/publication obligations.
