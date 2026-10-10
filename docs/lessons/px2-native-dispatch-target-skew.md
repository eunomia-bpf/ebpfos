# Uniform target counts did not price a skewed native dispatch workload

## What happened

The 2026-10-10 [prototype analysis](../../experiments/proto/native-dispatch-skew/README.md),
[summary](../../experiments/proto/native-dispatch-skew/results.csv),
[dispatch pairs](../../experiments/proto/native-dispatch-skew/dispatch.csv),
[frequency changes in dispatch cost](../../experiments/proto/native-dispatch-skew/skew.csv),
[absolute frequency pairs](../../experiments/proto/native-dispatch-skew/frequency.csv),
[warmup pairs](../../experiments/proto/native-dispatch-skew/warmup.csv),
[sharing pairs](../../experiments/proto/native-dispatch-skew/sharing.csv),
[all samples](../../experiments/proto/native-dispatch-skew/samples.csv),
[inputs](../../experiments/proto/native-dispatch-skew/inputs.csv),
[orders](../../experiments/proto/native-dispatch-skew/permutations.csv),
[functions](../../experiments/proto/native-dispatch-skew/functions.csv) and
[execution](../../experiments/proto/native-dispatch-skew/execution.csv) record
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

## Causes and limits

All four entries are the same functions across distributions. Default entries
have one indirect jump; branch entries have nine conditional branches,
including context/loop control. Target 0 still reaches its direct call through
three dispatch conditions, all not taken: the compiler creates no one-test
hot-target shortcut. Hot target 7 or profile-guided layout is not measured.
Frequency weights different branch paths and distinct callee addresses and
constants. Common code removes recompilation as an explanation, while
prediction/cache causes and the physical mechanism remain unisolated.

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

## Options and rule location

Measure target frequencies as well as closed-set size when studying dispatch
cost; a uniform workload can miss both a reduced advantage and a reversal.
Changing the hot identity is another concrete control, since branch direction
and code location differ. Neither control chooses a general dispatch or
placement policy, proves a BPF JIT gap, or predicts kernel-function/WK gains.
Workload variations do not license reordering kernel effects or changing
source selectors. [Design P2–P4/P6/P9](../design.md) owns compiler semantics
and performance; [AGENTS.md](../../AGENTS.md) owns evidence scope. No product
or kernel change and no new product check.

## Related lessons

[Dispatch shape and warmup](px2-native-dispatch-shape-warmup.md),
[shuffled-caller history](px2-shuffled-caller-warmup.md),
[performance attribution](performance-attribution.md).
