# Seeing a callee did not remove its call-boundary spills

The [callee-visibility prototype](../../experiments/proto/callee-visibility/README.md)
compared opaque, visible-but-`noinline`, and ordinarily inlined versions of
the same effectful callee in stock Linux KVM on 2026-10-10. Four and sixteen
volatile inputs were needed after the return. Clang 18 inferred stronger
attributes when it saw the body, but retaining the call produced identical
caller BPF bytes before relocation: the same 16/120-byte frames and 2/15
spill pairs remained. Paired visibility savings were near zero, with timing
spreads on both sides of zero.

Ordinary O2 inlining removed all spill storage and saved median 7.777/10.058
hardware cycles per iteration over 101 paired rounds. All six entries loaded
with unchanged stock limits; all 606 timed sums and final writes matched the
native arithmetic oracle. Raw: `results/proto-callee-visibility-20261010/`,
including optimization remarks, IR, actual JIT text and timing samples.

Visibility is not evidence that a retained call becomes cheap. This fixture
still needs the return value before mixing the inputs, and the real BPF call
convention still constrains allocation. Inlining also changes scheduling;
the result does not isolate spill costs or generalize to every known callee.
Keeping hot edges inside a component permits inlining under P6 in
[design.md](../design.md); this prototype adds no compiler or admission rule.
See also [live-value spills](px2-call-live-value-spills.md).
