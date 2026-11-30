# A value-preserving stack atomic lost its verifier range

A stored value can remain unchanged during execution while the verifier loses the bounds it knew for that storage. Admission of the atomic itself does not establish that later indexed accesses retain their proof.

## What happened

The [stack-barrier prototype](../../experiments/proto/archive/native-abi/stack-barrier-entry/analysis.md)
in [7cf8d5b0](https://github.com/eunomia-bpf/ebpfos/commit/7cf8d5b0) measured stock admission in KVM on 2026-10-10. Clang 18.1.3 BPF v3 retained
`__sync_fetch_and_add(&local, 0)` for both ordinary and volatile initialized
64-bit locals and selected atomic OR-by-zero. Both six-instruction programs
admitted and returned their input values during execution.

The actual verifier log nevertheless changed `fp-8=scalar(...)` to
`fp-8=mmmmmmmm` at the atomic. Reload returned `scalar()` without the earlier
bounds. A matched control used `len & 7` as an eight-byte global's index:
without the atomic it admitted; with the atomic it rejected at pointer addition
with `unbounded min value`. The intended rejection is retained in
`results/px3-stack-barrier-20261010-05/bpf/range-negative.log.gz`; the full
verifier logs are in that run's compressed guest archive. It was not executed.

## Root cause

The retained verifier log identifies the stack slot becoming untracked bytes at the atomic and the subsequent reload becoming an unconstrained scalar. This is a loss of abstract range information, separately from the observed equal executed values. No claim is made that all atomic forms or program types behave identically.

## Options and trade-offs

Inference: stock admission of a barrier operation does not promise retention
of the abstract value stored at its destination. Reusing a live index saves
scratch storage but can lose the proof needed by later accesses. Separate
initialized scratch costs a stack slot and preserves that source value's
independent proof; faithfully preserving ordering remains a distinct compiler
obligation. Adding a runtime bound solely to obtain admission would not answer
that obligation. No verifier or product compiler was changed here.

## Decision and rule location

Current requirements are [Design P3/P4 and Performance](../../docs/design.md), with
idiom ownership in [Implementation](../../docs/implementation.md). These bounded
controls establish a toolchain fact, not a general barrier lowering or ordering
proof. [LLVM fence selection](llvm-fence.md) records the separate backend gap.

## Notice it early

Use a bounded value later as an actual access index and compare the verifier's stack state before/after the atomic. Keep a passing no-atomic baseline and retain the rejected program without executing it.

## Related lessons

[Pointer-OR baseline](bpf-stack-index-or-selection.md), [nested entry storage](stack-barrier-nested-entry.md), [locked scratch sharing](locked-barrier-scratch-false-sharing.md), [LLVM acquire/release selection](llvm18-acquire-release-selection.md).
