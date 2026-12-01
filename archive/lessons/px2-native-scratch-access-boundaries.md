# Fixed instructions still had different scratch-access costs

Equal instruction counts and fixed code addresses do not fix the cost of the memory accesses they execute. A code-quality control needs the actual access geometry before attributing a timing difference to the compiler's instructions.

## What happened

[0c39d60c](https://github.com/eunomia-bpf/ebpfos/commit/0c39d60c), the [native scratch-placement prototype](../../experiments/proto/archive/native-abi/native-scratch-placement/analysis.md),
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

## Root cause

The address geometry is observed; the hardware cause is not isolated. These
results combine complete fill/fold loops, not individual load/store latencies.
They do not distinguish cache, store-forwarding or translation effects, and
virtual 4 KiB boundaries do not establish the mapping's translation-page size.
Native static storage is different from BPF private per-CPU storage. The
[earlier JIT control](px2-resident-jit-timing-spread.md) recorded encoded
private-frame address operands, not resolved per-CPU pointers, so this result
does not explain its timing reversal.

## Options and trade-offs

Fixing code and varying data addresses costs a bounded native diagnostic and better distinguishes placement from instruction changes. Same-pointer controls and checking surrounding bytes protect against harness differences. It still does not isolate cache, store-forwarding or translation mechanisms. Aligning or relocating Linux objects solely to reproduce these timings would change source layout and sharing, contrary to [Design P4](../../docs/design.md). A measured source-faithful lowering must use its actual memory context, widths and authority with unchanged stock checks. No universal penalty or product speedup follows from this control.

## Decision and rule location

Instruction counts alone miss data-placement costs. Retain access widths,
actual address geometry and same-pointer controls when narrowing a measured
code-quality gap. This adds no layout rewrite, admission rule or verifier/JIT
change. Source equality and performance obligations remain in
[design.md](../../docs/design.md) (P4/P6), and real execution evidence in
[CONTRIBUTING.md](../../CONTRIBUTING.md). Raw:
`results/proto-native-scratch-placement-20261010/`, compressed.

## Notice it early

Retain actual pointer values, widths, boundary crossings and paired same-pointer controls. Check complete outputs and guard bytes; encoded private-frame operands alone do not identify the runtime address or translation geometry.

## Related lessons

[Resident JIT variation](px2-resident-jit-timing-spread.md), [exported branch encodings](px2-exported-loop-branch-encoding.md), [source load alignment](source-load-width-and-alignment.md), [performance attribution](performance-attribution.md).
