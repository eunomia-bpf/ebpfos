# Branch-selected loop bounds added work at one shared static call

One emitted call site and one loop body do not guarantee equal proof work
across callers. Branch-dependent scalar ranges can change caller-context
verification even when an independently bounded global has the same code.

## What happened

The [shared-call bound prototype](../../experiments/proto/archive/loops/branch-loop-bounds/analysis.md)
tested eight branches and one emitted call per input, with uniform mask 63,
ascending masks `[1,3,7,15,23,31,47,63]`, or the reversed assignment. Each
branch also chose the recurrence seed and post-call addition. Masks define
the toy operation; they are not added caps on Linux work.

On 2026-10-10 [aff2dfcb](https://github.com/eunomia-bpf/ebpfos/commit/aff2dfcb)
recorded canonical stock Linux 7.1.8 #10 (`2d3e88d9f`), one-vCPU KVM and
ordinary program BTF. LLVM 18.1.3/O2/BPF v3 emitted one shared call and identical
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

Raw `results/proto-branch-loop-bounds-20261010/` (~2.7 MiB compressed)
retains full IR, objects, pair-byte comparisons, verifier logs, native results
and summary. All logs are complete; execution cycles and load wall time are
unmeasured. The [history report](../history/2026-10-10-proto-branch-loop-bounds-rounds.md)
retains the recipe.

## Root cause

Inference: different caller loop ranges reduced verification reuse at the
shared static call. Whole-program counts establish the work difference;
they do not count individual callee visits or identify the first explored
branch. In particular, narrower source counts are not automatically cheaper
to verify. The [seed-only branch control](px2-branch-call-merging.md) had near-equal
static/global work, while [distinct repeated calls](px2-repeated-loop-proof-work.md)
had much larger static growth. Call sites, caller facts and independent
callee bounds all matter.

## Options and trade-offs

Static verification retains caller ranges but can explore more contexts.
Independent global verification can reduce this work when its own source
supplies a sufficient bound; it loses ordinary caller-only range facts.
Recovering an adequate contract needs compiler work and a sound stock-supported
representation. Moving equivalent source computations across a boundary
could be measured separately, but changing selector-to-bound mapping is not
an equivalent layout control. Imposing this toy mask on Linux would alter
source work. [Design P3/P4/P9](../../docs/design.md) requires unchanged verification
and faithful source behavior; these counts support no runtime speedup or
general law about narrower counts.

## Decision and rule location

The global's own count mask supplied its independent termination bound;
[caller bounds alone](px2-global-loop-caller-bounds.md) would not do so.
No verifier rule/budget, product compiler rule or WK admission changed.
Existing semantic-equality and honest-evidence requirements remain in
[AGENTS.md](../../AGENTS.md), with proof boundaries in
[design.md](../../docs/design.md). The measured range/context effect remains a
diagnostic, with its causal interpretation explicitly inferred rather
than a direct count of repeated callee analyses.

## Notice it early

Inspect the actual shared site and pre-call ranges, then compare processed
instructions and states rather than only emitted/JIT sizes. Retain the
selector mapping and source semantics when designing equivalent pairs.
Do not infer an exploration order or callee-visit count from whole-program
statistics alone.

## Related lessons

[Merged branch-local calls](px2-branch-call-merging.md),
[repeated-loop proof work](px2-repeated-loop-proof-work.md),
[caller bounds across globals](px2-global-loop-caller-bounds.md),
[small-loop proof cost](px2-loop-proof-work.md).
