# Branch-selected loop bounds added work at one shared static call

The [shared-call bound prototype](../../experiments/proto/branch-loop-bounds/README.md)
tested eight branches and one emitted call per input, with uniform mask 63,
ascending masks `[1,3,7,15,23,31,47,63]`, or the reversed assignment. Each
branch also chose the recurrence seed and post-call addition. Masks define
the toy operation; they are not added caps on Linux work.

On 2026-10-10 LLVM 18.1.3/O2/BPF v3 emitted one shared call and identical
nine-slot callee bytes in all six static/global objects. Caller bytes matched
within each linkage pair before ELF relocations. Canonical stock KVM admitted
all six and retained named global success for all three independent callees.
All 24,576 native-oracle results matched, including large raw counts/selectors
and unsigned wraparound seeds.

Uniform static/global work was 380/379 processed instructions. Ascending
bounds used 679/381; descending used 668/381. Static total/peak states were
11/11, 23/20 and 20/18 respectively; globals used 11/11 throughout. Thus
sharing the site and emitted body did not keep static proof work close to
global work once the count's branch-dependent ranges varied. The reversed
assignment changed static work despite equal emitted/JIT sizes and the same
set of bounds. The selector-to-bound mapping changes behavior, so this is
not a layout-only comparison of semantically identical programs.

Inference: different caller loop ranges reduced verification reuse at the
shared static call. Whole-program counts establish the work difference;
they do not count individual callee visits or identify the first explored
branch. In particular, narrower source counts are not automatically cheaper
to verify. The [seed-only branch control](px2-branch-call-merging.md) had near-equal
static/global work, while [distinct repeated calls](px2-repeated-loop-proof-work.md)
had much larger static growth. Call sites, caller facts and independent
callee bounds all matter.

The global's own count mask supplied its independent termination bound;
[caller bounds alone](px2-global-loop-caller-bounds.md) would not do so.
No verifier rule/budget, product compiler rule or WK admission changed.
Existing semantic-equality and honest-evidence requirements remain in
[AGENTS.md](../../AGENTS.md), with proof boundaries in
[design.md](../design.md). Raw:
`results/proto-branch-loop-bounds-20261010/`, compressed.
