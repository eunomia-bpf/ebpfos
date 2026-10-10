# Syscall-driven re-entry did not establish kernel continuation cost

A userspace-triggered bounded-step fixture can show saved arithmetic progress and measure its own dispatch overhead, yet cannot establish the cost or semantic correctness of the compiled kernel’s continuation runtime under locks, interrupts or other effects.

## What happened

On 2026-10-10 [8fb4b341](https://github.com/eunomia-bpf/ebpfos/commit/8fb4b341) executed five admitted recurrence fixtures for exactly 4,096 iterations, with native results matching across 31 timing samples. Steps saved recurrence value, sum and progress in a map; userspace `getpid` triggered syscall tracepoint re-entry. Steps from 1 to 4,096 iterations amortized the measured entry cost. [The report](../../experiments/proto/loop-shapes/README.md) and `results/proto-loop-shapes-20261010/` retain samples, bracket costs and the unattached-syscall subtraction.

Subtracting that syscall batch still leaves tracepoint and state-save work. One guest CPU had uncontrolled host scheduling/frequency. Locks, IRQ state and arbitrary kernel effects were not tested; the result earns zero source-function admission credit. This lane did not rerun it.

## Root cause

The fixture’s entry path and state model differ from the required compiled runtime. Its saved arithmetic state is only a subset of kernel continuation obligations.

## Options and trade-offs

Small quanta bound verification work but increase dispatch/state-save overhead. Larger steps amortize that overhead but may require more proof work and retain context longer. A direct compiled re-entry path needs extra compiler/runtime effort to preserve the original CPU, lock, interrupt and effect semantics. Syscall triggers are convenient diagnostics but P3/P4/P6/P7 require measuring the eventual path separately, under unchanged stock admission.

## Decision and rule location

[Design Execution and Performance](../design.md) own faithful resumable steps and measured runtime cost; [AGENTS.md](../../AGENTS.md) prevents promoting a bounded control to a proof.

## Notice it early

List the state and effects a continuation must retain, and measure the actual re-entry mechanism separately from the arithmetic body.

## Related lessons

[px2 loop proof work](px2-loop-proof-work.md), [loop caps short io](loop-caps-short-io.md), [execution context](execution-context.md), [performance attribution](performance-attribution.md).
