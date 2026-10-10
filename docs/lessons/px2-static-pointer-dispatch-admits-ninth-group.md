# Static pointer dispatch admitted the ninth group after global caller failure

## What happened

The [bound-36 prototype](../../experiments/proto/bpf-loop-record-static-at-36/README.md)
compared static pointer dispatch with global stock nonnull pointer dispatch
on Linux 7.1.8 #10 in one-vCPU KVM. Static admitted at 654,630 processed
instructions, 32,275 total states and 1,533 peak states. Global exhausted work
at 1,000,001 while still forming a record address in the caller. All 592
admitted BPF and 1,184 native cases matched the bounded oracle. Raw is
compressed under `results/proto-bpf-loop-record-static-at-36-20261010/`;
report and adjacent CSV retain verdicts, full failure, contracts and checks.

## Cause and limits

Matching unlinked entry/dispatcher code and physical pointer arguments give
different admission under static caller context versus an independent global
nonnull contract. No independent global dispatcher check starts before
failure. The complete global log ends at caller slot 124 with masked record
offset 504, then the stock work limit; there is no nullable-read rejection.
The opening `UNKNOWN` entry-prototype diagnostic is informational here.

Static bound 35 to 36 adds 156,753 processed instructions and 6,350 total
states, while admitting both and retaining 345,370 instructions of budget at
36. Only two guard immediate bytes change between those bounds, and entry
relocation tuples match. This measures one adjacent group boundary, not a
per-iteration charge or monotonicity theorem. The global counter is a failed
prefix and cannot be treated as a completed proof comparison. Successful
static logs retain aggregate statistics, not detailed pruning behavior or
per-function work. Static also admitted at the previously measured bound 40;
its first failing bound remains unknown.

## Trade-offs and notice it early

An independently verified contract can leave a pointer-rich caller harder to
verify than a static caller-context boundary, even with matching instructions.
Inspect the stage reached, call arguments and all resource counters before
selecting a boundary. The compiler still needs faithful source contracts;
this fixture adds no generic lowering or BTF promotion rule. No cycles,
re-entry costs, pointer chains, field authority, lane-U decision or WK gain
were measured. Bounded final snapshots establish no intermediate-write,
fault or concurrent equivalence proof.

## Rule location and related lessons

Faithful compilation and stock semantics stay in [design](../design.md) and
[AGENTS.md](../../AGENTS.md).
[Processed work and state counts diverged at 35](px2-static-pointer-dispatch-work-and-states-diverge.md),
[nonnull did not reduce bound-40 caller work](px2-nonnull-contract-does-not-reduce-caller-work.md),
[smaller caller exposed nullable callee checking](px2-smaller-loop-reveals-nullable-global-callee.md).
