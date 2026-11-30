# LLVM merged branch-local calls before the verifier could distinguish them

A source fixture can lose the intended experimental distinction during
optimization. Calls written in different branches do not establish distinct
verifier call sites when LLVM has already merged them into one emitted call.

## What happened

The [branch-call prototype](../../experiments/proto/archive/loops/branch-loop-call-sites/analysis.md)
attempted to compare one call inside each of 2/8/32 mutually exclusive
branches with a shared call after those branches. Each input executes one
pure unsigned recurrence operation; only its seed and post-call addition
vary by branch. Static/global linkage supplied an additional comparison.

On 2026-10-10 [f51b377c](https://github.com/eunomia-bpf/ebpfos/commit/f51b377c)
recorded LLVM 18.1.3/O2/BPF v3, ordinary program BTF and canonical stock
Linux 7.1.8 #10 (`2d3e88d9f`) in one-vCPU KVM. LLVM had merged all branch-local versions to
one call in optimized IR. BPF disassembly confirmed one call per object and
one identical nine-slot callee in all twelve objects. The 8/32-branch
source-placement pairs had identical caller bytes before ELF relocations;
the two-branch pairs had different bytes with equal lengths and proof work.
The proposed comparison of distinct emitted sites with a common site was
therefore not established by this source fixture.

Canonical stock KVM admitted all twelve. Both source placements used the
same proof work: static/global processed instructions were 359/349 at two
branches, 378/375 at eight, and 497/492 at thirty-two. Total/peak states at
thirty-two were 23/23 for either linkage. Every global retained named callee
success. All 86,016 native-oracle comparisons matched, including large raw
counts/selectors and unsigned wraparound seeds.

Raw `results/proto-branch-loop-call-sites-20261010/` (~6.7 MiB compressed)
retains executed sources, optimized IR, exact objects, logs and comparisons;
the [history report](../history/2026-10-10-proto-branch-loop-call-sites-rounds.md)
retains reproduction. Logs are complete, budgets unchanged and rejected
source-placement hypotheses remain unmeasured rather than called failures
of the stock verifier.

## Root cause

LLVM selected branch-dependent arguments and the post-call addition before
one shared pure call. The verifier saw that optimized program, not separate
source call positions. In this fixture static work stayed close to global
work despite many incoming branches. The [repeated-call result](px2-repeated-loop-proof-work.md)
is different: all calls execute and distinct emitted sites incur repeated
static loop work. Neither observation establishes reuse for arbitrary
branch-dependent values or permission to merge effectful Linux calls.

## Options and trade-offs

Inspecting optimized IR and BPF calls costs little and prevents attribution
to a distinction absent from the program. Changing a fixture to retain more
calls requires checking the resulting semantics and bytes; adding effects
just to defeat merging would change the comparison. Disabling optimization
could retain sites but would measure a different compiler recipe and code
quality. The chosen report preserves the converged result and its open
question. [Design P2/P4/P9](../../docs/design.md) requires faithful optimized Linux
and stock proof boundaries, not hand-edited bytecode. These proof counts
and bounded oracle matches supply no runtime speed or whole-image gain.

## Decision and rule location

No compiler pass, verifier rule, budget or product behavior changed. The
callee's mask is an explicit toy operation, not a permissible cap on Linux
work. Existing source-equality and evidence requirements remain in
[AGENTS.md](../../AGENTS.md), with function/global verification boundaries in
[design.md](../../docs/design.md). The intended comparison of distinct emitted sites
against a shared site remains unestablished; the optimized control is retained.

## Notice it early

Count emitted calls and compare optimized IR before interpreting source
placement as a proof boundary. Check caller bytes before relocations, callee
bodies and call metadata separately. Do not label a compiler-converged pair
as a verifier experiment with different sites.

## Related lessons

[Repeated static-call proof work](px2-repeated-loop-proof-work.md),
[branch-selected loop ranges](px2-shared-call-loop-bounds.md),
[caller bounds across globals](px2-global-loop-caller-bounds.md),
[optimizer attributes and effects](optimizer-attributes-effects.md).
