# A numeric-switch probability hint disappeared before native code generation

A source probability hint is not a retained profile or a changed instruction sequence. Here the hint disappeared during optimization, yet two timing sites with identical unlinked text still produced some negative paired contrasts. Attributing those differences to a shortcut would price an optimization that did not appear. [Analysis](../../experiments/proto/archive/dispatch/native-dispatch-probability/analysis.md).

## What happened

The 2026-10-10 [publication 15d4d364](https://github.com/eunomia-bpf/ebpfos/commit/15d4d3643a5851fcc23d2484314ebb80ca0f8cc6), [prototype analysis](../../experiments/proto/archive/dispatch/native-dispatch-probability/analysis.md),
[timing summary](../../experiments/proto/archive/dispatch/native-dispatch-probability/results.csv),
[paired source variants](../../experiments/proto/archive/dispatch/native-dispatch-probability/dispatch.csv),
[mismatch contrasts](../../experiments/proto/archive/dispatch/native-dispatch-probability/mismatch.csv),
[identity pairs](../../experiments/proto/archive/dispatch/native-dispatch-probability/identity.csv),
[warmup](../../experiments/proto/archive/dispatch/native-dispatch-probability/warmup.csv),
[sharing](../../experiments/proto/archive/dispatch/native-dispatch-probability/sharing.csv),
[all samples](../../experiments/proto/archive/dispatch/native-dispatch-probability/samples.csv),
[inputs](../../experiments/proto/archive/dispatch/native-dispatch-probability/config.csv),
[orders](../../experiments/proto/archive/dispatch/native-dispatch-probability/permutations.csv),
[functions](../../experiments/proto/archive/dispatch/native-dispatch-probability/functions.csv),
[optimized IR](../../experiments/proto/archive/dispatch/native-dispatch-probability/ir.csv),
[initial IR](../../experiments/proto/archive/dispatch/native-dispatch-probability/frontend.csv),
[text/relocations](../../experiments/proto/archive/dispatch/native-dispatch-probability/code.csv) and
[execution](../../experiments/proto/archive/dispatch/native-dispatch-probability/execution.csv)
record one-vCPU/4-GiB KVM, unchanged canonical Linux 7.1.8 #10,
native user-space Clang 18.1.3 O2/static x86 code.
Raw: `results/proto-native-dispatch-probability-20261010/`. Initial/optimized IR
and text comparisons are host compiler diagnostics; execution is KVM.
No BPF loads or verifier runs.

Plain entries switch on the selected numeric target. Hinted entries assign
`selected = __builtin_expect_with_probability(selected, 0, 0.890625)` before
the same switch. Both use `-fno-jump-tables` and link without LTO. Each style's
eight noinline recurrences compile once and serve both entries. Initial
compiler IR contains one `llvm.expect.with.probability.i64` call per hinted
entry, with probability 0.890625. Optimized IR contains neither that intrinsic
nor branch-weight metadata, for either style. Plain entries have no intrinsic.

Plain/hinted unlinked entry text is identical, 221 bytes per style, with
identical nine relocations. Linked entries retain nine conditional branches
including context/batch control, eight static direct call sites, no indirect
jumps and three pushes/pops. Target 0 still passes three not-taken dispatch
conditions; target 7 passes three taken conditions. No shortcut appeared.
The two linked entry locations are 224 bytes apart per style, so call
relocation displacements differ despite identical object text/relocations.

All 4,848 timed batches match independent single-step sums, final fields and
unchanged inputs. Two 256-record workloads make 228 calls to target 0 or 7,
with four calls to each other target and four equally represented seeds per
target. Counts 0/15/112, seed ordering, permutation indices and work counts
match. For each count, 101 trials rotate two workloads, two source entries,
two body placements and two histories. Replayed history runs the timed order
four times; fresh runs four other orders. Tables restore outside timing.

Four zero-step hinted-minus-plain middle halves are negative even though the
hint changes no unlinked code. For hot0/shared/replayed, the median is −1.789
cycles/record, middle half −2.324 to −1.414 (four positive pairs of 101).
For hot7/shared/replayed, whose source expectation is wrong, it is −0.723,
−1.297 to −0.156 (23 positive). Every 15/112-step middle half crosses zero.
These are source-site/window comparisons, not evidence of a shortcut gain or
of a cost for a retained incorrect profile. Both source forms lack weights.

## Root cause

The hint exists in initial IR but disappears before final optimized IR
without retained weights. The exact pass or implementation reason is not
isolated. Any claim about that pass or a hardware timing cause would be an inference. This observation concerns an assignment before a numeric switch;
it does not establish that Boolean guards, direct switch expressions, other
compilers or other targets handle probability hints the same way. The earlier
[BPF loop control](px2-loop-branch-likelihood.md) retained weights without
changing code, a different observed outcome.

Identical unlinked text does not make two timing sites identical: linked
locations, call displacements and preceding execution differ. Common callees
stay fixed; cache/prediction causes remain unisolated. Fresh describes immediate
history, not cleared hardware state or globally unseen input. Host scheduling,
contention, affinity and frequency are uncontrolled. Quartiles are descriptive,
not confidence intervals. No equivalence or universal cost claim follows.

All 183 negative adjusted-cycle samples, zero negative adjusted TSC samples
and every outlier remain, without filtering, scaling or timed-variant
multiplexing. One common empty-call baseline/trial cancels exactly in paired
contrasts; separate windows remain noisy. Hardware cycles and TSC ticks are
separate; guest clocksource was unobserved. Matching aggregate outputs does
not establish every volatile store, fault or concurrent observation.

## Options and trade-offs

Inspect initial IR, optimized profile data and emitted code before pricing a
hint. A Boolean dominant-target guard is a further concrete compiler control;
its retained metadata and actual dispatch path need their own measurement.
No general hint/placement policy, BPF JIT gap, kernel-function speed or WK gain
follows. Workload selector/permutation changes do not license kernel effect
reordering.

Adding a numeric hint is cheap but requires checking whether profile metadata and the intended path survive. A Boolean guard or profile-guided build is a different compiler control, requiring new IR/code inspection and measurement; this run establishes neither. Common callees remove body recompilation as a confound at separate-build effort, but duplicated entries retain different linked addresses and call displacements. Product hints must preserve every Linux path and effect; they cannot become input assertions or hide an error path from the stock verifier. Native-only timing measures no stock-verifier work, compiled-kernel speed or switching cost under [the design](../../docs/design.md).

## Decision and rule location

Report discarded metadata and unchanged unlinked code rather than a hint benefit, keeping every paired site/window contrast. The [analysis](../../experiments/proto/archive/dispatch/native-dispatch-probability/analysis.md) owns this control's scope; [Design P2–P4/P6/P9](../../docs/design.md) owns semantics and performance;
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence scope. No product/kernel change or
new product gate.

## Notice it early

Read initial IR, optimized weights, unlinked text/relocations and actual linked sites before naming a measured difference after a hint. Keep zero-work controls and mismatched source expectations: both can expose a claimed mechanism absent from the code. The [frontend](../../experiments/proto/archive/dispatch/native-dispatch-probability/frontend.csv), [optimized IR](../../experiments/proto/archive/dispatch/native-dispatch-probability/ir.csv) and [code](../../experiments/proto/archive/dispatch/native-dispatch-probability/code.csv) record those stages. A later site comparison cannot recover a discarded profile.

## Related lessons

[Target position](px2-native-dispatch-hot-position.md),
[target frequency](px2-native-dispatch-target-skew.md),
[zero weight is not unreachable](zero-weight-not-unreachable.md),
[performance attribution](performance-attribution.md).
