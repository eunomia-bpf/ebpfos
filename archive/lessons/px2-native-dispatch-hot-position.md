# Different branch directions did not establish a relative dispatch penalty

Linked code showed different branch directions for two equally dominant native targets, but the measured change in relative dispatch cost remained inconclusive. Reading a penalty from disassembly would turn an observed path into an unsupported timing claim; reading the inconclusive contrast as equality would make the opposite error. [Analysis](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/analysis.md).

## What happened

The 2026-10-10 [publication fb0a629d](https://github.com/eunomia-bpf/ebpfos/commit/fb0a629d3c0c3b42d1509d0285461f4ad7925518), [analysis](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/analysis.md),
[summary](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/results.csv),
[target-position contrasts](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/position.csv),
[dispatch pairs](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/dispatch.csv),
[absolute identity pairs](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/identity.csv),
[warmup](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/warmup.csv),
[sharing](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/sharing.csv),
[all samples](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/samples.csv),
[inputs](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/config.csv),
[orders](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/permutations.csv),
[functions](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/functions.csv),
[execution](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/execution.csv)
and [attempts](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/attempts.csv)
record a host build diagnostic followed by one-vCPU/4-GiB KVM, unchanged
canonical Linux 7.1.8 #10, native Clang 18.1.3 O2/static x86 code.
Raw: `results/proto-native-dispatch-hot-position-20261010/` and
`results/proto-native-dispatch-hot-position-20261010-retry/`.
No BPF loads or verifier runs.

The initial build never reached KVM; [the workload-label replacement lesson](workload-label-replacement-changed-library-identifier.md) records its separate source-edit trap, retained failed source and corrected retry. The successful verdict belongs to that retry. All 4,848 timed batches match independent single-step
sums, final fields and unchanged inputs.

Both workloads make 228 calls to one dominant target and four to each other
target per 256-record batch. Swapping selectors 0 and 7 changes the dominant
identity; selectors 1–6, counts and seeds stay fixed. Each target receives
four seeds equally. Same permutation indices preserve the timed seed order.
Each style's eight recurrences compile once, called by default-table and
branch-tree entries. The same entries and callee addresses serve both
workloads. Counts 0/15/112 give identical arithmetic/helper work per workload.
Target constants change outputs, so each input table has its own oracle.

For each count, 101 trials rotate two workloads, two histories, two dispatch
forms and two loop-body placements. Replayed history runs the timed order
four times; fresh runs four others. Complete tables restore outside windows.
The linked branch tree reaches target 0 through three not-taken conditions,
and target 7 through three taken conditions; neither gets a one-test shortcut.
This path follows from disassembly and selectors, not a branch-event counter.

All 12 paired `(tree − table)hot7 − (tree − table)hot0` changes have middle
halves crossing zero. For replayed 112-step inline execution, the median
change is +1.164 cycles/record, middle half −0.816 to +2.324 (67 positive
pairs of 101). Fresh shared execution gives +0.699, −1.742 to +3.398
(59 positive). This descriptive measure does not establish a consistent
relative change; it does not prove equal costs. All 24 underlying
branch-tree-minus-table comparisons have negative middle halves in this run.

Zero-step replayed inline costs rise for hot7 in both forms: table +0.742
(+0.441 to +1.453), tree +0.441 (+0.039 to +0.824). Their paired relative
change is −0.484 (−1.254 to +0.461), computed from four windows per trial.
Marginal timing changes can coexist with an inconclusive relative comparison.

## Root cause

Branch directions differ, but a penalty cannot be read from them alone.
The target swap also weights different callee constants/addresses and table
destinations. Physical branch-prediction/cache causes remain unisolated; naming them would be an inference.
Dispatch forms have different entry frames, registers, loop code and layout.
Code is held fixed across workloads, not across dispatch forms.

Fresh describes immediate warmups, not globally unseen input or cleared
predictors/caches; preceding variants may have used the timed order. Host
contention, scheduling, affinity and frequency are uncontrolled. Quartiles
describe a run rather than confidence intervals or an equivalence bound.

All 55 negative adjusted-cycle values, zero negative adjusted TSC values
and every outlier remain, without filtering, scaling or timed-variant
multiplexing. One common empty-call baseline/trial cancels exactly in paired
contrasts; separate windows still have noise. Hardware cycles and TSC ticks
stay separate; guest clocksource was unobserved. Matching aggregates does not
establish every volatile store, fault or concurrent observation.

## Options and trade-offs

Measure the specific target paths rather than assigning costs from branch
directions or target-set size. A branch-probability hint is a further compiler
control, requiring inspection of what actually changes before measuring it.
No general dispatch/placement policy, BPF JIT gap, kernel-function speed or
WK gain follows. Changing selectors is a workload variation, not a permitted
source transformation.

Inspecting branch paths is cheap and identifies a concrete control; it cannot price those paths. Paired target swaps cost more executions and distinct output oracles while keeping compiled code fixed. A larger or more controlled study might narrow uncertainty at greater effort; this run justifies neither a universal penalty nor equal cost. Probability hints would change compiled code and need their own admission and semantic checks before product use. Faithful Linux target selection and effects remain mandatory, and native timing provides no stock-verifier result under [the design](../../docs/design.md).

## Decision and rule location

Retain every contrast and report that this control did not establish a consistent relative change. The [analysis](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/analysis.md) records the decision; [Design P2–P4/P6/P9](../../docs/design.md) owns semantics and
performance; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence scope. No product or
kernel change and no new product check.

## Notice it early

Separate the path inferred from disassembly, measured absolute costs, and paired relative contrast. Check all cells rather than choosing a positive median, and define an equivalence bound before claiming equal cost. The [position contrasts](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/position.csv) and [absolute identity pairs](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/identity.csv) make those different conclusions visible.

## Related lessons

[Target frequency](px2-native-dispatch-target-skew.md),
[dispatch shape and warmup](px2-native-dispatch-shape-warmup.md),
[performance attribution](performance-attribution.md).
