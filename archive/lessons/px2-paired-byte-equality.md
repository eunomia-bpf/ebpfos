# A masked byte equality loop admitted but amplified caller-context work

An admitted bounded loop can still have sharply different verifier cost when checked in different callers. Neither a masked exit copy nor successful independent global verification predicts the cost of every static caller arrangement.

## What happened

On 2026-10-10 [d70a8d18](https://github.com/eunomia-bpf/ebpfos/commit/d70a8d18) published the
[Prototype and analysis](../../experiments/proto/archive/native-abi/paired-byte-equality/analysis.md),
[eight-row CSV](../../experiments/proto/archive/native-abi/paired-byte-equality/results.csv), raw
`results/proto-paired-byte-equality-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM.

Changing only `completed < pairs` to `completed != pairs` in the source
retained an i8 loop PHI and increment where the
[previous upward loop](px2-paired-byte-counter.md#px2-paired-byte-up-counter) widened to i64.
The source bound stays unsigned 32-bit, 0–31, and the recurrence/arguments
stay 64-bit. Zero initialization, increment by one and this bound establish
equal source work without wrapping; they do not justify changing arbitrary
Linux loop comparisons. All eight static/global and caller-mask variants
loaded and matched 32,768 native cases.

Emitted byte BPF carries `w3`, copies it to `r6`, masks that copy with 255
and tests equality against the bounded `r2`. The actual carried register
remains unmasked. This form admitted, despite the
[byte countdown](px2-paired-byte-counter.md) also using a masked exit copy
and exhausting the pending-path limit. Mask/copy presence alone therefore
does not diagnose a stock rejection. The u32 control is also transformed:
optimized IR counts upward, while emitted BPF counts down to zero. The
measurement identifies final forms without assigning an individual LLVM
pass or isolating comparison from width and direction.

The byte loop costs 22 callee slots, 84 program slots and 427 JIT bytes,
versus 19/81/408 for u32. Static/global callee pairs match and all loaded
callee bytes match emitted bytes. With ascending caller masks, byte/u32
process 569/330 instructions, total states 24/22 and peaks 22/22.
Reversing the same masks yields 13,077/322 instructions, total states
199/19 and peaks 186/19: 40.6 times the control's processed work. Named
globals verify independently at 322/259 instructions, total/peak states
11/11 for both widths and mask assignments. No stock limit was reached.
Cycles and verification time were not measured; aggregate counts do not
establish the exact state-pruning cause.

## Root cause

The final progress/test representation and caller bounds both affect stock analysis. The byte countdown's rejection and this equality form's admission show that mask/copy presence alone is insufficient diagnosis. The precise pruning mechanism behind the 40.6-fold static difference remains unestablished; aggregate counters describe cost rather than individual state equivalence.

## Options and trade-offs

Equality preserves byte source semantics here and stock admission, but
adds code and highly uneven caller-context proof cost. A source width or
an admitted global alone cannot predict static verification cost. Inspect
optimized IR, actual progress/exit registers and representative caller
bounds together. This is a prototype finding, with no product rule or WK
credit. [CONTRIBUTING.md](../../CONTRIBUTING.md) and
[design P2–P4 and Measurement](../../docs/design.md) own unchanged stock semantics,
semantic preservation and evidence scope; LS owns the lesson index.

Replacing `<` with `!=` in arbitrary Linux can change behavior if progress skips or wraps; the fixture's increment-by-one and representable bound justify only this case. Retaining the byte form exposes its actual code/proof cost; widening needs a source-semantic argument and another control. Independent globals avoid these particular caller-bound differences but do not make static helpers cheap. These choices cost compiler/testing effort, preserve stock rules and fit P2–P4; no runtime performance conclusion follows.

## Decision and rule location

The prototype keeps the final forms and each caller arrangement in its CSV. [Design Verification/Measurement](../../docs/design.md) owns real stock admission and cost accounting; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failures and limits. No product rule was installed.

## Notice it early

Test the same callee in independent-global and static caller contexts, reversing otherwise identical masks. Inspect the u32 control too: source direction need not be emitted direction. Preserve full counts instead of reducing every successful load to one Boolean.

## Related lessons

[Upward byte widening](px2-paired-byte-counter.md#px2-paired-byte-up-counter), [bound narrowing](px2-paired-byte-bound.md), [static caller bounds](px2-shared-call-loop-bounds.md), [byte countdown](px2-paired-byte-counter.md).
