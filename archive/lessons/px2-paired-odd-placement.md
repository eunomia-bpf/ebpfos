# Moving the odd recurrence step changed proof work without changing code size

A semantics-preserving loop rearrangement can change verifier work in opposite directions for different callers, even when instruction and JIT sizes stay equal. Equal output size is therefore insufficient evidence for a generally better lowering.

## What happened

On 2026-10-10 [f2747aa7](https://github.com/eunomia-bpf/ebpfos/commit/f2747aa7) recorded this placement comparison.

[Prototype and analysis](../../experiments/proto/archive/native-abi/paired-odd-placement/analysis.md),
[eight-row CSV](../../experiments/proto/archive/native-abi/paired-odd-placement/results.csv), raw
`results/proto-paired-odd-placement-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU KVM; no product compiler change
or WK admission gain.

A pure unsigned recurrence with a source-defined 0–63 step count was
implemented as pairs plus one odd step, placed either after or before the
loop. All eight programs loaded and matched 32,768 native cases, including
odd, nonzero even and zero counts. Both placements kept two 64-bit scalar
arguments, one shared call, identical caller bytes before relocation,
19 callee slots, 81 whole-program slots and 414 JIT bytes. Loaded callee
bytes matched emitted bytes. LLVM fused each pair into the same multiply
and add constants; moving the odd branch changed callee ordering and
register assignments.

For ascending caller masks, static processed instructions rose 330→356,
total/peak states 22/22→24/23 and maximum states/instruction fell 5→4.
For descending masks, static processed instructions fell 322→315,
total states stayed 19 and peak states fell 19→17, with maximum four.
Independently verified globals stayed at 259 processed instructions and
maximum three, but total/peak states rose 11/11→12/12 for either mask
assignment. No verifier limit was reached.

## Root cause

Equal source work and equal code size do not imply equal verifier work.
The direction of the static cost change depends on the caller's branch
arrangement in this fixture. Aggregate level-one statistics do not reveal
the exact pruning cause, and JIT bytes do not measure cycles. The odd step
can move here because every update applies the same pure function; real
Linux loops need their effects, early exits and ordering preserved.

## Options and trade-offs

Keeping the odd step after the loop preserves the simple paired source form. Moving it before is valid for this repeated pure function, with equal measured size, but helps descending static masks and hurts ascending ones. Selecting one placement globally from either isolated result would ignore the counterexample. Context-sensitive selection adds compiler analysis and measurement effort and still needs a sound source-equivalence argument. Reordering effectful Linux operations can change observable behavior and is unsupported by this control. [Design P2/P3/P4 and Measurement](../../docs/design.md) requires faithful source lowering and actual stock admission; equal JIT bytes establish no performance benefit.

## Decision and rule location

No product placement rule was adopted. The [prototype and CSV](../../experiments/proto/archive/native-abi/paired-odd-placement/analysis.md) preserve both directions and linkage forms; [Design Measurement](../../docs/design.md) owns honest gain and timing scope. Aggregate verifier statistics do not prove a particular pruning mechanism.

## Notice it early

Cross both placements with both caller mask orders and static/global linkage. Check the original step count and every result before interpreting proof work. Save code and state statistics together; an unchanged size or one lower count cannot justify a universal placement rule.

## Related lessons

[Pairing recurrence steps](px2-loop-pairing.md), [counter direction](px2-loop-counter-direction.md), [shared-call loop bounds](px2-shared-call-loop-bounds.md), [global caller bounds](px2-global-loop-caller-bounds.md).
