# Stack barrier storage survived actual hard-interrupt re-entry

CPU-local storage need not belong to one active call. Interrupt re-entry can alias an outer call's live word; preserving that value needs a storage lifetime tied to each invocation rather than merely to its CPU.

## What happened

On 2026-10-10 [7cf8d5b0](https://github.com/eunomia-bpf/ebpfos/commit/7cf8d5b0), the [stack-barrier prototype](../../experiments/proto/archive/native-abi/stack-barrier-entry/analysis.md)
ran a stock-admitted 256-operation function from a native task and from a
100-us hard hrtimer on the same vCPU, using different seeds. The socket-filter
JIT allocated an eight-byte word at `rbp-8`, rather than a private per-CPU
stack. Real interrupted IP offsets `0x2e` and `0x31` identified 2,074 entries
after initialization and before the task's final read. All 100,000 outer calls
and 2,083 timer calls returned their own values. IRQ, explicit RCU nesting and
preemption state were unchanged by the timer's compiled call.

A shared-word variant deliberately made storage aliasing visible by writing
the entry's seed and reading it after the loop: it produced 2,104 wrong outer
values. The separate native guest also kept the local value and exposed 2,169
shared-word errors. Raw serial logs, IP counts, kernel/verifier archives and
exact JIT disassembly are compressed under
`results/px3-stack-barrier-20261010-05/`.

## Root cause

The shared control made the outer and interrupt calls write one observable word, while the measured socket-filter JIT gave each call its own machine stack word. Interrupted instruction offsets establish actual overlap. The result demonstrates this storage distinction under task-to-hardirq nesting; it does not characterize NMI or adaptive private stacks.

## Options and trade-offs

Inference: a slot belonging to each active call preserved the observed state
across this entry nesting. A per-CPU word is not necessarily per-call storage.
A dedicated shared dummy word can still implement a barrier when its value is
unobservable, with the contention measured by the
[prior prototype](../../experiments/proto/archive/performance/barrier-scratch-contention/analysis.md).
Using live source state as scratch adds value-preservation obligations.
Separate call-local scratch costs stack capacity and initialization; storage
on adaptive private stacks or under NMI entry needs its own evidence.

## Decision and rule location

[Design P4/P7 and Execution](../../docs/design.md) owns faithful semantics and entry
contexts. These are bounded task-to-hardirq observations, not a general
nesting or memory-ordering proof. Timed short calls include native entry work;
the median 32.367-ns compiled call versus 20.110-ns native `smp_mb` call is not
an isolated instruction comparison or a product performance result.

## Notice it early

Record interrupted instruction addresses with the outer value actually live. Include a shared-storage negative that makes aliasing visible, inspect the exact JIT storage mode, and compare entry IRQ/RCU/preemption state before and after the nested call.

## Related lessons

[Stack atomic range loss](stack-atomic-range-loss.md), [locked scratch sharing](locked-barrier-scratch-false-sharing.md), [per-CPU identity](percpu-pointer-cpu-identity.md), [hardirq over softirq](hardirq-nests-over-softirq.md), [private-stack call chains](px2-private-stack-call-chains.md).
