# LLVM merged branch-local calls before the verifier could distinguish them

The [branch-call prototype](../../experiments/proto/branch-loop-call-sites/README.md)
attempted to compare one call inside each of 2/8/32 mutually exclusive
branches with a shared call after those branches. Each input executes one
pure unsigned recurrence operation; only its seed and post-call addition
vary by branch. Static/global linkage supplied an additional comparison.

On 2026-10-10 LLVM 18.1.3/O2 had already merged all branch-local versions to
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

Count emitted calls and inspect optimized IR before interpreting a source
placement as a verification boundary. This compiler had already converged
the calls, and static proof work stayed close to global proof work despite
many incoming branches. The [repeated-call result](px2-repeated-loop-proof-work.md)
is different: all calls execute and distinct emitted sites incur repeated
static loop work. Neither observation establishes reuse for arbitrary
branch-dependent values or permission to merge effectful Linux calls.

No compiler pass, verifier rule, budget or product behavior changed. The
callee's mask is an explicit toy operation, not a permissible cap on Linux
work. Existing source-equality and evidence requirements remain in
[AGENTS.md](../../AGENTS.md), with function/global verification boundaries in
[design.md](../design.md). Raw:
`results/proto-branch-loop-call-sites-20261010/`, compressed.
