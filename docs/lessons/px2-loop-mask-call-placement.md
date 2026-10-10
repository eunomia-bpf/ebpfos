# Moving a loop mask across the call did not remove caller-context work

The [mask-placement prototype](../../experiments/proto/call-bound-mask-placement/README.md)
compared equivalent entry operations with a selected count mask applied in
the caller or inside a shared noinline callee. Eight branches selected masks
`[1,3,7,15,23,31,47,63]` or that list reversed. Static/global linkage supplied
paired proof-boundary comparisons. The callee always had its own final
`n & 63` operation, so independent termination already had a source bound.

On 2026-10-10 LLVM 18.1.3/O2/BPF v3 retained one call per object. Moving the
AND added a scalar mask argument and one callee slot: two arguments/nine
slots became three/ten. Total emitted/translated size stayed 71 slots. The
register AND changed from 64-bit in the caller to 32-bit inside the callee,
where only the low six bits remained relevant before the loop. Within each
static/global pair the caller and callee bytes matched; bodies across
placements were different. JIT length fell from 372 to 371 bytes, with no
cycle timing performed.

Canonical stock KVM admitted all eight, with named callee success for all
four globals. Ascending static work increased from 679 to 686 processed
instructions; descending from 668 to 676. Global work remained 381 for all
placements and assignments, with 11/11 total/peak states. Ascending static
total/peak states changed from 23/20 to 24/23; descending remained 20/18.
All 32,768 native-oracle comparisons matched, including large raw
counts/selectors and wraparound seeds.

Moving an equivalent operation across a call boundary can also change its
arguments and selected instruction width. It did not remove the extra
static proof work from the [branch-bound control](px2-shared-call-loop-bounds.md),
and unchanged total code size did not predict equal proof counts. These
whole-program statistics do not count individual callee analyses. The
one-byte JIT saving establishes size only, not runtime speed. Moving pure
arithmetic in this fixture does not authorize moving effectful Linux code
or imposing its toy bounds on Linux inputs.

No product compiler pass, verifier rule, budget or WK admission changed.
Existing semantic-equality and honest-evidence requirements remain in
[AGENTS.md](../../AGENTS.md); proof boundaries remain in
[design.md](../design.md). Raw:
`results/proto-call-bound-mask-placement-20261010/`, compressed.
