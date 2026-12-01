# Syscall-driven re-entry did not establish kernel continuation cost

A userspace-triggered bounded-step fixture can show saved arithmetic progress and measure its own dispatch overhead, yet cannot establish the cost or semantic correctness of the compiled kernel’s continuation runtime under locks, interrupts or other effects.

## What happened

On 2026-10-10 [8fb4b341](https://github.com/eunomia-bpf/ebpfos/commit/8fb4b341) executed five admitted recurrence fixtures for exactly 4,096 iterations, with native results matching across 31 timing samples. Steps saved recurrence value, sum and progress in a map; userspace `getpid` triggered syscall tracepoint re-entry. Steps from 1 to 4,096 iterations amortized the measured entry cost. [The report](../../experiments/proto/archive/loops/loop-shapes/analysis.md) and `results/proto-loop-shapes-20261010/` retain samples, bracket costs and the unattached-syscall subtraction.

Subtracting that syscall batch still leaves tracepoint and state-save work. One guest CPU had uncontrolled host scheduling/frequency. Locks, IRQ state and arbitrary kernel effects were not tested; the result earns zero source-function admission credit. This workstream did not rerun it.

## Root cause

The fixture’s entry path and state model differ from the required compiled runtime. Its saved arithmetic state is only a subset of kernel continuation obligations.

## Options and trade-offs

Small quanta bound verification work but increase dispatch/state-save overhead. Larger steps amortize that overhead but may require more proof work and retain context longer. A direct compiled re-entry path needs extra compiler/runtime effort to preserve the original CPU, lock, interrupt and effect semantics. Syscall triggers are convenient diagnostics but P3/P4/P6/P7 require measuring the eventual path separately, under unchanged stock admission.

## Decision and rule location

[Design Execution and Performance](../../docs/design.md) own faithful resumable steps and measured runtime cost; [CONTRIBUTING.md](../../CONTRIBUTING.md) prevents promoting a bounded control to a proof.

## Notice it early

List the state and effects a continuation must retain, and measure the actual re-entry mechanism separately from the arithmetic body.

## Related lessons

[px2 loop proof work](px2-loop-proof-work.md), [loop caps short io](loop-caps-short-io.md), [execution context](../../docs/dev/lessons/execution-context.md), [performance attribution](performance-attribution.md).

## Actual bitmap LLVM cut, 2026-10-11

The [bitmap-loop-step prototype](../../experiments/proto/bitmap-loop-step/analysis.md)
replaces the saved `__bitmap_weight` backedge with a pending return while
retaining its completion branch and last-word mask. Separate native x86 builds
of the original and transformed LLVM bodies complete 8,197 fixed-record inputs
at quanta 1/4/16: 24,591 comparisons, zero mismatches, 321,468 pending returns.
The longest operation uses 64/16/4 physical calls. Dropping the count changes
7,440 answers; resetting the word index prevents completion in 7,936 diagnostic
cases. These wrong controls never supply a source completion.

An eight-byte scalar cursor holds word index/count and excludes original
arguments. Twelve staged argument-cell changes require the original captured
bitmap value; the [snapshot lesson](checkpoint-scalar-snapshots.md) owns that
fact. Larger groups are ordinary calls to the same finite primitive, with
completion checked between calls, rather than a larger source work cap.

Stock KVM admits the finite primitive and four-/sixteen-call groups with named
independent successes: 117/143/263 processed instructions, 6/9/21 total and peak
states. The unchanged original still reaches 1,000,001. The primitive grows
from the original 92 slots to 100; its stack drops from 24 to zero bytes.
Adjacent CSVs and raw `results/proto-bitmap-loop-step-20261011/` retain those
load-only verdicts separately from native completion. No BPF entry executes,
no cycle or frame-transport cost is measured, and no all-source/WK admission
or compiled dispatcher is established. Finite-step admission still leaves
same-CPU/context re-entry, typed pointer extent/lifetime and valid cursor origin
as obligations of the compiled runtime. This extends the existing scoped
observation, without a new dispatch mechanism or verifier rule.
