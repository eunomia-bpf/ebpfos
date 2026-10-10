# Fixed instructions still had different scratch-access costs

The [native scratch-placement prototype](../../experiments/proto/native-scratch-placement/README.md)
kept two loop functions and their code addresses fixed while selecting only
data addresses at run time. Each filled and folded sixteen eight-byte words,
with either a backward conditional branch or an exit branch plus backward
jump. One stock KVM guest matched 32,768 varied input/content/boundary-byte
checks and 6,464 timed sums on 2026-10-10.

Eight-byte-aligned shifts had no clear paired penalty: middle-half spreads
crossed zero in both branch forms and both address cohorts. Unaligned word
accesses crossing a 4 KiB boundary had positive paired ranges in all four
sampled shifts: median penalties 7.001–9.697 cycles per call for the single
backedge and 4.679–8.049 for exit/jump. Unaligned within-page penalties were
smaller and inconsistent. Same-pointer comparisons also crossed zero.

The address geometry is observed; the hardware cause is not isolated. These
results combine complete fill/fold loops, not individual load/store latencies.
They do not distinguish cache, store-forwarding or translation effects, and
virtual 4 KiB boundaries do not establish the mapping's translation-page size.
Native static storage is different from BPF private per-CPU storage. The
[earlier JIT control](px2-resident-jit-timing-spread.md) recorded encoded
private-frame address operands, not resolved per-CPU pointers, so this result
does not explain its timing reversal.

Instruction counts alone miss data-placement costs. Retain access widths,
actual address geometry and same-pointer controls when narrowing a measured
code-quality gap. This adds no layout rewrite, admission rule or verifier/JIT
change. Source equality and performance obligations remain in
[design.md](../design.md) (P4/P6), and real execution evidence in
[AGENTS.md](../../AGENTS.md). Raw:
`results/proto-native-scratch-placement-20261010/`, compressed.
