# Resident copies of one BPF object reversed the timing comparison

The [JIT load-placement prototype](../../experiments/proto/jit-load-placement/README.md)
kept eight copies of each cold-path variant resident in one unchanged stock
KVM guest on 2026-10-10. It rotated copy order and alternated inline/outlined
order for 101 paired rounds per copy in each of three input cohorts. All
16 loads passed; all 4,848 timed sums matched the native arithmetic oracle.

Within a variant, BPF/JIT sizes and instruction sequences were identical
apart from reported address operands. Verifier work was also identical for
all its copies. Code, loop alignment, private-frame and map placement varied.
The same all-error workload gave paired outlining savings from −18.793 to
+9.918 hardware cycles per input. Hot-only results ranged from −1.008 to
+2.037 cycles. Every copy's middle-half paired range excluded zero, but the
sign changed between copies. A narrow within-copy spread did not capture the
much larger between-copy spread.

The previous [cold-frame control](px2-cold-outlining-proof-work.md) varied
batch size and guest together. This control holds those fixed and still
reverses the comparison. It does not isolate code alignment from branch
prediction, private-stack/map placement or temporal effects; host scheduling
and frequency remain uncontrolled. No causal alignment rule or universal
call cost follows from it.

Compare separately compiler output, verifier work and execution timing.
Repeating samples of one load can understate the uncertainty relevant to
component loading/replacement. Retaining actual JIT placement and sampling
resident copies is a small diagnostic; it grants no admission or performance
claim for real Linux functions. Current obligations stay in
[design.md](../design.md) (P3/P6) and [AGENTS.md](../../AGENTS.md) (execution
evidence); see also [performance attribution](performance-attribution.md).
Raw: `results/proto-jit-load-placement-20261010/`, compressed.
