# Re-entering a loop could reload a value the source captured once

A resumable loop must retain source values computed before the loop, including values used after completion. Recomputing a mutable load or effectful call on each entry changes behavior even when the loop's PHIs are restored correctly.

## What happened

[5d4bf5c6](https://github.com/eunomia-bpf/ebpfos/commit/5d4bf5c6), 2026-10-05, and the [complete snapshot record](../history/toolchain-before-end-state/p-loop-native-entries/SNAPSHOTS.md) save integer invariants that cannot be recomputed from current arguments. Its differential deliberately changes the invariant's source memory inside the loop; 1,000 new snapshot cases and 5,000 prior cases pass. In four-vCPU KVM, a 24-byte frame retains the original entry counter over 600 parent entries for 280 logical calls and 1,200 child entries for 600 calls. Parent/child admit at 813/723 processed instructions; the original control exceeds one million. Pointer and oversized snapshots remain unsupported. The frozen full-cohort recipe stays 13 compiled out of 1,031, with admission and running unmeasured. Raw: `results/p-loop-snapshots-20261005/`.

## Root cause

Inference from the control: a value invariant in the source loop is not necessarily repeatable at a new physical entry. Its load or call has a source-time meaning, and completion code can still depend on it.

## Options and trade-offs

Recompute pure argument-derived values to save frame space. Save mutable-load and call results to preserve source behavior, paying storage and dispatch cost and introducing typed lifetime obligations for pointers. Rerunning effectful preludes or dropping values to fit a frame violates fidelity. The historical 64-byte/64-iteration subset is a control limitation, not a stock limit or proof for arbitrary kernel scopes. [Design Execution, P4/P7 and Performance](../design.md) requires faithful same-CPU compiled re-entry and measured cost.

## Decision and rule location

The scalar subset was extended; its native entry machinery was later [retired](../design.md). Pointer state, locks, IRQ/RCU scopes and restart effects remain open in the compiled runtime. Rules live in Design Execution and Safety, not in the old fixture's quantum.

## Notice it early

Change pre-loop source memory during the loop and inspect both iteration and completion values. Count logical calls separately from physical entries and test that prelude effects execute once.

## Related lessons

[Bounded I/O continuation](loop-caps-short-io.md), [checkpoint exit PHIs](checkpoint-exit-phi.md), [entry restart partial effects](px1-entry-restart-partial-effects.md).

## Bitmap argument-record capture, 2026-10-11

The [bitmap LLVM-cut prototype](../../experiments/proto/bitmap-loop-step/analysis.md)
keeps a word index and count in an eight-byte scalar cursor, but re-enters its
saved scalar-tail prelude. That prelude reads the encoded bitmap address from
an argument cell. A fixed bit count permits recomputing the word limit; the
memory-loaded address needs its original value or an immutable argument record.

Twelve native stock-KVM controls change that cell after the first pending
return, keeping both old/new bitmaps allocated and unchanged. Re-reading the
new cell changes every answer; freezing the original encoded value preserves
all twelve original-source results. This staged control isolates argument
capture, not live bitmap mutation. The main fixed-record comparisons complete
24,591 source/step/oracle pairs at quanta 1/4/16 with zero differences.
Raw: `results/proto-bitmap-loop-step-20261011/`; adjacent argument-record,
case and summary CSVs retain outputs and scope.

These are native executions of compiled original/cut LLVM bodies, not a
compiled re-entry runtime or pointer-authority proof. Eight scalar bytes exclude
captured arguments, their storage and lifetime. Retaining cursor PHIs alone
cannot justify reloading a value the source captured once. This updates the
existing capture obligation; no scalar-pointer storage rule is introduced.
