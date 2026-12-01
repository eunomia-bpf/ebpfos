# Boolean probability metadata survived and shortened one native target path

A retained likelihood hint can shorten a native dispatch path without predicting its cost around longer work. The matched control changed branch layout and text, but identical unlinked code at different sites also changed timing. Source probability, emitted code and measured execution therefore need separate evidence before choosing a kernel dispatch policy. [Native analysis](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/analysis.md).

## What happened

[9a6e443a](https://github.com/eunomia-bpf/ebpfos/commit/9a6e443a88976d5681755248355a474cdfbc83d5) published this control on 2026-10-10.

The 2026-10-10 [analysis](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/analysis.md),
[summary](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/results.csv),
[three-form pairs](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/dispatch.csv),
[target-change contrasts](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/mismatch.csv),
[identity pairs](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/identity.csv),
[warmup](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/warmup.csv),
[sharing](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/sharing.csv),
[all samples](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/samples.csv),
[inputs](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/config.csv),
[orders](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/permutations.csv),
[functions](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/functions.csv),
[optimized IR](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/ir.csv),
[initial IR](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/frontend.csv),
[text comparisons](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/code.csv),
[manually inspected paths](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/paths.csv)
and [execution](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/execution.csv)
record one-vCPU/4-GiB KVM, unchanged canonical Linux 7.1.8 #10, native
user-space Clang 18.1.3 O2/static x86 code. Raw:
`results/proto-native-dispatch-boolean-hint-20261010/`. IR/code comparison is
host compiler diagnosis; execution is KVM. No BPF loads or verifier runs.

The three entries per body style are the original eight-case branch tree,
an explicit unhinted target-0 call/continue before the closed switch, and
the same Boolean guard through
`__builtin_expect_with_probability(selected == 0, 1, 0.890625)`.
All compile with `-fno-jump-tables` and link without LTO. Each style's eight
noinline recurrences compile once and serve all entries at common addresses.

Both guards fold into optimized switches. The unhinted guard loses its
shortcut: it has the same 221-byte unlinked text and nine relocations as the
tree. The hinted guard retains branch weights and becomes 185 bytes per
style. All six entries retain nine static conditional branches including
context/batch control, eight static direct call sites and three pushes/pops.
The hinted target-0 path has one taken dispatch condition rather than three
not-taken conditions. Target 7 has four conditions, one taken, rather than
three taken. These counts come from linked-code inspection, not event counters.

The retained case-0 weight prints `i32 -469762048`; its unsigned 32-bit value
is 3,825,205,248. Other eight weights are 58,720,256 each. A signed textual
spelling is not a negative probability. Profile information is not evidence
that a live source edge may be removed or that a loop terminates.

All 4,848 timed batches match independent single-step sums, final fields and
unchanged inputs. Each 256-record workload makes 228 calls to target 0 or 7,
four to every other target, and four seeds equally within each target.
Counts 0/112, timed seed order and permutation indices match between workloads;
target constants change values, requiring distinct oracles. For each count,
101 trials rotate 24 combinations of entry, style, history and target workload.
Replayed history runs the timed order four times; fresh runs four other orders.
Tables restore outside every execution window.

For zero-step shared/replayed execution, hinted-minus-unhinted-guard cost is
−1.703 cycles/record with hot0, middle half −2.062 to −1.168, versus +0.680
with hot7, +0.043 to +1.125. The paired change is +2.090 (+1.164 to +2.957;
87 positive pairs of 101). Yet at 112 steps, hot0/shared/replayed gives
+1.695 (+0.059 to +3.316), while hot7/inline/fresh gives −1.688
(−4.531 to −0.496). A shorter hot path and matching probability are not a
sufficient cost model around longer work. Other middle halves include zero.

The identical-code control also changes timing: zero/hot0/inline/replayed
unhinted-guard-minus-tree is −1.871 (−2.414 to −1.453). Its code is equal
before relocation, but entry locations, call displacements and prior history
are different. This limits attribution of the hinted result to branch depth.

## Root cause

A Boolean source guard retains profile information that the preceding
[numeric assignment control](px2-native-dispatch-probability-loss.md) lost.
Observed optimized metadata and emitted code establish the difference;
the exact compiler pass responsible is not isolated. Native results do not
establish what the BPF backend or verifier will do with the same form.

The hint changes branch layout, loop placement, instruction encoding/padding
and call-site positions. Static branch totals stay the same while path depth
changes. No per-branch instruction price or physical cache/prediction cause is
isolated. The unhinted guard is a separate linked site despite equal object
text; profile-guided compilation also does not promise hot fall-through.

Fresh describes immediate history, not globally unseen input or cleared
hardware state. Host contention, scheduling, affinity and frequency are
uncontrolled. Quartiles describe one run, not confidence intervals.
All 91 negative adjusted-cycle samples, zero negative adjusted TSC samples
and every outlier remain, without filtering, scaling or timed-variant
multiplexing. Common baselines cancel exactly in paired contrasts; separate
windows remain noisy. Hardware cycles and TSC ticks are separate; clocksource
was unobserved. Aggregate matches do not establish every volatile store,
fault or concurrent observation.

## Options and trade-offs

The original switch preserves every target with little implementation effort. An explicit unhinted guard costs source complexity but folds back to the same unlinked code here. A probability-bearing Boolean guard retains all paths and changes layout, at the cost of profiling and workload-dependent performance risk; matching its hot-target expectation still does not ensure a gain around long bodies. Profile-guided compilation could use observed distributions with additional build effort, but also needs invalidatable assumptions and faithful source effects. Deleting rare targets or weakening verifier checks would not preserve Linux semantics. These are compiler choices, not authorization to alter selector values or reorder kernel effects. [Actual metadata/code and timing controls](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/analysis.md), [Design Compilation and Performance](../../docs/design.md).

## Decision and rule location

Compare source form, retained weights, actual code and timings separately.
The separately published [BPF control](px2-bpf-boolean-dispatch-proof-work.md) now measures emitted code and admission; it establishes no cycle saving. Neither control transfers the native shortcut or timings into a general
hint/dispatch policy, Linux-function speed or WK gain follows. Workload
selector/permutation changes do not license kernel effect reordering.
[Design P2–P4/P6/P9](../../docs/design.md) owns semantics and performance;
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence scope. No product/kernel change or
new product gate.

## Notice it early

Check the hint after optimization, inspect linked paths and include a relocated identical-code control. Match complete timed records and histories, retain negative baseline-adjusted samples and outliers, and report short and long bodies with both matching and mismatched target distributions. The [fifteen extracts](../../experiments/proto/archive/dispatch/native-dispatch-boolean-hint/analysis.md) keep static inferred path counts distinct from event counters and quartiles distinct from confidence intervals.

## Related lessons

[Retained BPF loop weights](px2-loop-branch-likelihood.md),
[numeric-switch hint loss](px2-native-dispatch-probability-loss.md),
[zero weight is not unreachable](zero-weight-not-unreachable.md),
[performance attribution](performance-attribution.md).

[BPF code and stock proof work](px2-bpf-boolean-dispatch-proof-work.md) is the separately executed backend follow-up.
