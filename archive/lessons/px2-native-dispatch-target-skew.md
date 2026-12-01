# Uniform target counts did not price a skewed native dispatch workload

A closed set of eight targets does not have one dispatch cost: changing their frequencies changed the size and direction of the native table-versus-tree comparison despite common compiled code and matched timed seed order. Uniform counts would have missed this workload dependence. [Analysis](../../experiments/proto/archive/dispatch/native-dispatch-skew/analysis.md).

## What happened

The 2026-10-10 [publication e9a41016](https://github.com/eunomia-bpf/ebpfos/commit/e9a410162ed97713c5433db259d645eb7509775d), [prototype analysis](../../experiments/proto/archive/dispatch/native-dispatch-skew/analysis.md),
[summary](../../experiments/proto/archive/dispatch/native-dispatch-skew/results.csv),
[dispatch pairs](../../experiments/proto/archive/dispatch/native-dispatch-skew/dispatch.csv),
[frequency changes in dispatch cost](../../experiments/proto/archive/dispatch/native-dispatch-skew/skew.csv),
[absolute frequency pairs](../../experiments/proto/archive/dispatch/native-dispatch-skew/frequency.csv),
[warmup pairs](../../experiments/proto/archive/dispatch/native-dispatch-skew/warmup.csv),
[sharing pairs](../../experiments/proto/archive/dispatch/native-dispatch-skew/sharing.csv),
[all samples](../../experiments/proto/archive/dispatch/native-dispatch-skew/samples.csv),
[inputs](../../experiments/proto/archive/dispatch/native-dispatch-skew/config.csv),
[orders](../../experiments/proto/archive/dispatch/native-dispatch-skew/permutations.csv),
[functions](../../experiments/proto/archive/dispatch/native-dispatch-skew/functions.csv) and
[execution](../../experiments/proto/archive/dispatch/native-dispatch-skew/execution.csv) record
one-vCPU/4-GiB KVM, unchanged canonical Linux 7.1.8 #10, native Clang 18.1.3
O2/static x86 code. Raw: `results/proto-native-dispatch-skew-20261010/`.
No BPF program loads or verifier runs; this is a compiler control.

Uniform use makes 32 calls to each of eight targets per 256-record batch.
Skewed use makes 228 calls to target 0 and four to each other target, with
four equally represented seeds within every target. Only source selectors
change: counts, seed order, permutation indices, entries and common callee
code/addresses stay fixed. Counts are 0, 15 or 112, with identical update and
shared-helper call counts per distribution. Each style's eight recurrences
compile once and are called by both default-table and branch-tree entries.
Selector-specific constants change results; each table has its own oracle.

All 4,848 timed batches match independent single-step sums, final fields and
unchanged input tables. For each count, 101 trials rotate all 16 variants:
two distributions, two dispatch forms, two body placements, two histories.
Replayed history runs the timed order four times; fresh runs four others.
Tables restore outside every execution window. Both distributions use the
same source permutation, so their timed seed order also matches.

At 112 steps, replayed inline tree-minus-table cost changes from −25.172
cycles/record (middle half −26.730 to −24.160) with uniform use to −4.094
(−5.371 to −3.176) with skew. The paired change in relative dispatch cost is
+20.969 (+17.445 to +22.973; 86 positive pairs of 101). Hotter target use does
not necessarily improve either form: the replayed inline tree itself rises
by +2.078 (+1.211 to +3.758), while the table falls by −18.930
(−20.406 to −16.891).

Fresh shared 112-step tree-minus-table cost changes from +5.055 (+3.562 to
+7.789) to −2.602 (−4.156 to −0.254). The paired change is −7.754
(−13.375 to −4.738; 18 positive pairs). The direction of the change depends
on count, body placement and immediate history. Changes whose middle halves
cross zero remain inconclusive by this descriptive measure; all are retained.

## Root cause

All four entries are the same functions across distributions. Default entries
have one indirect jump; branch entries have nine conditional branches,
including context/loop control. Target 0 still reaches its direct call through
three dispatch conditions, all not taken: the compiler creates no one-test
hot-target shortcut. Hot target 7 or profile-guided layout is not measured in this control; the [later target-position control](px2-native-dispatch-hot-position.md) addresses the former separately.
Frequency weights different branch paths and distinct callee addresses and
constants. Common code removes recompilation as an explanation, while
prediction/cache causes and the physical mechanism remain unisolated. Naming such a mechanism would be an inference.

Dispatch variants have different entry frames, registers, induction code and
layout. Earlier variants may have executed the timed order; fresh describes
four immediately preceding different permutations, not globally unseen input
or cleared hardware state. Host scheduling, contention, affinity and frequency
are uncontrolled. Quartiles describe one run, not confidence intervals.

One empty-call baseline per trial cancels exactly in the paired differences,
including four-window contrasts. Separate windows still have noise. All 67
negative adjusted-cycle samples and zero negative adjusted TSC samples remain,
with no filtering, scaling or timed-variant multiplexing. Hardware cycles and
TSC ticks stay separate; guest clocksource was unobserved. Matching aggregate
outputs does not establish every volatile store or concurrent observation.

## Options and trade-offs

Measure target frequencies as well as closed-set size when studying dispatch
cost; a uniform workload can miss both a reduced advantage and a reversal.
Changing the hot identity is another concrete control, since branch direction
and code location differ. Neither control chooses a general dispatch or
placement policy, proves a BPF JIT gap, or predicts kernel-function/WK gains.
Workload variations do not license reordering kernel effects or changing
source selectors.

Uniform workloads are cheap and cover every target but give all paths equal weight. Matched skew controls cost additional executions and independent output checks; they keep compiled code fixed while changing selectors and target constants. Probability hints or profile-guided layout require separate code inspection and measurement. A product optimization must preserve Linux target selection and effects; native timing neither discharges that requirement nor demonstrates stock-verifier acceptance under [the design](../../docs/design.md).

## Decision and rule location

Report the frequency-dependent comparisons and defer a general dispatch policy. The [analysis](../../experiments/proto/archive/dispatch/native-dispatch-skew/analysis.md) owns this control's scope; [Design P2–P4/P6/P9](../../docs/design.md) owns compiler semantics
and performance; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence scope. No product
or kernel change and no new product check.

## Notice it early

Record per-target counts, keep absolute costs beside relative contrasts, and inspect whether a supposed hot path gets a shorter branch route. Here [inputs](../../experiments/proto/archive/dispatch/native-dispatch-skew/config.csv), [frequency pairs](../../experiments/proto/archive/dispatch/native-dispatch-skew/frequency.csv) and [dispatch contrasts](../../experiments/proto/archive/dispatch/native-dispatch-skew/skew.csv) show that a smaller advantage need not mean either implementation became faster.

## Related lessons

[Dispatch shape and warmup](px2-native-dispatch-shape-warmup.md),
[shuffled-caller history](px2-shuffled-caller-warmup.md),
[performance attribution](performance-attribution.md).
