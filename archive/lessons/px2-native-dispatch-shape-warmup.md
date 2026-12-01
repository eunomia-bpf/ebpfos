# A native dispatch option changed both code shape and warmup sensitivity

A compiler flag that replaces a jump table with conditional branches also changes the entry's frame and register allocation. Pricing dispatch from one replayed workload can attribute a whole-entry difference to one instruction choice and miss sensitivity to recent execution history; this native control demonstrates both limits without measuring compiled Linux or BPF. [Analysis](../../experiments/proto/archive/dispatch/native-dispatch-warmup/analysis.md).

## What happened

The 2026-10-10 [publication a80ad047](https://github.com/eunomia-bpf/ebpfos/commit/a80ad047a04a882fc626dc2130cc8a67cc103530), [prototype analysis](../../experiments/proto/archive/dispatch/native-dispatch-warmup/analysis.md),
[timing summary](../../experiments/proto/archive/dispatch/native-dispatch-warmup/results.csv),
[warmup pairs](../../experiments/proto/archive/dispatch/native-dispatch-warmup/warmup.csv),
[dispatch pairs](../../experiments/proto/archive/dispatch/native-dispatch-warmup/dispatch.csv),
[sharing pairs](../../experiments/proto/archive/dispatch/native-dispatch-warmup/sharing.csv),
[four-window contrasts](../../experiments/proto/archive/dispatch/native-dispatch-warmup/contrasts.csv),
[all samples](../../experiments/proto/archive/dispatch/native-dispatch-warmup/samples.csv),
[functions](../../experiments/proto/archive/dispatch/native-dispatch-warmup/functions.csv),
[records](../../experiments/proto/archive/dispatch/native-dispatch-warmup/config.csv),
[permutations](../../experiments/proto/archive/dispatch/native-dispatch-warmup/permutations.csv)
and [execution](../../experiments/proto/archive/dispatch/native-dispatch-warmup/execution.csv)
record one-vCPU/4-GiB KVM on unchanged canonical Linux 7.1.8 #10, native
user-space Clang 18.1.3 O2/static x86 code. Raw:
`results/proto-native-dispatch-warmup-20261010/`. No BPF program loads or
verifier runs; this is a native compiler control.

Eight inline recurrences and eight shared-body recurrences compile once.
Each style has two dispatch entries, default switch and `-fno-jump-tables`,
that call the same bodies at the same guest addresses. All 2,424 timed
batches match independent single-step sums/final fields with unchanged inputs.
All variants time the same complete 256-record permutation per trial. Replayed
history warms with that permutation four times; fresh history warms with four
others, then restores the timed table outside timing. Counts are fixed at
0/15/112, with 101 trials rotating all eight variants per count.

Default entries are 160 text bytes with one indirect jump, two conditional
branches and five pushes/four pops. The flag produces 221-byte branch trees,
zero indirect jumps, nine conditional branches and three pushes/three pops.
Both retain eight static direct call sites. Counts include context/batch
control; text excludes jump-table data/alignment. The table's extra alignment
push is reclaimed by stack adjustment. Dispatch choice also changed entry
register allocation and frame setup while the callees stayed common.

At 112 steps, fresh-minus-replayed cost is +1.062 inline (middle half −0.711
to +2.980) and +0.434 shared (−1.262 to +2.129) for tables; trees give +24.461
(+13.730 to +35.047) and +12.012 (+8.777 to +15.105). The paired change in
warmup cost from table to tree is +25.492 inline (+12.207 to +35.312; 89
positive pairs) and +10.535 shared (+3.152 to +15.105; 78 positive).
Zero/15-step changes in warmup cost have middle halves crossing zero.

Replayed 112-step tree-minus-table cost is −26.562 inline (−28.375 to −24.637)
and −7.977 shared (−9.789 to −6.164). Fresh costs are −4.688 (−12.848 to
+7.789) and +3.379 (+0.641 to +6.062). A replay-only comparison would miss
the observed loss of a consistent inline advantage and the shared-path reversal
through the middle half. These remain distributions from one control run.

## Root cause

Holding common callee code/addresses fixed removes a callee-recompilation
confound. It does not turn a source switch option into a single-instruction
experiment: entry branch layout, induction/register code, frame setup and
entry addresses differ. The measured history contrast is consistent with
history-sensitive execution; branch prediction, cache effects and the
physical cause are not isolated; naming a particular hardware mechanism would be an inference. Inline bodies are leaves; shared bodies
preserve registers and call a helper, common within each style.

Fresh specifies four different immediate warmups, not cleared predictors or
globally unseen records. Earlier variants may have executed the timed order.
Complete records preserve work counts/caller inputs, while temporal seed
ordering changes along with callers. No source-effect reordering is licensed.
Actual guest addresses and linked call targets document the common-body
control; there is no new product identity or admission gate.

One empty-call baseline per trial cancels in both paired and four-window
contrasts, but windows remain separate. All 33 negative adjusted-cycle values,
zero negative adjusted TSC values and all outliers remain, with no filtering,
scaling or timed-variant multiplexing. For example, zero/replayed/table/inline
trial 65 measured 19,036 cycles against an 86,277 baseline: −67,241 adjusted
cycles, not negative work. Clocksource was unobserved. Host contention,
frequency and scheduling were uncontrolled. Quartiles are descriptive, not
confidence intervals. Matching aggregate outputs does not establish every
volatile store, fault or concurrent observation.

## Options and trade-offs

A native branch-tree control helps study dispatch representation, but needs
its own code inspection and multiple immediate histories. Do not infer a BPF
instruction-quality gap from a native jump-table comparison alone, or assume
matching dispatch forms gives matching frames or register allocation. A
skewed target distribution is another measured workload, not an extrapolation
from uniform counts. These choices cost compiler/measurement effort; no
Linux-function speed, WK gain or general dispatch/placement policy follows.
Recompiling the complete caller and callee is inexpensive but mixes dispatch with body changes. Linking common callees costs separate build units and inspection and removes that confound while retaining entry differences. Varying immediate warmups with timed records fixed adds measurement effort. None of these native options establishes stock-verifier acceptance. A product choice still requires faithful Linux effects and compiled-unit admission under the function/type safety model in [the design](../../docs/design.md).

## Decision and rule location

Keep the result as a native control, report complete entry differences and both histories, and defer a product dispatch choice. The [analysis](../../experiments/proto/archive/dispatch/native-dispatch-warmup/analysis.md) records the scope. [Design P2–P4/P6/P9](../../docs/design.md) owns semantics/performance;
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence scope. No product or kernel change.

## Notice it early

Inspect linked entry code, call targets, frames and common callee addresses before naming a timing difference after a branch instruction. Pair the same records across histories and retain zero-work samples, negative adjusted values and reversals. Here the [functions](../../experiments/proto/archive/dispatch/native-dispatch-warmup/functions.csv) and [contrasts](../../experiments/proto/archive/dispatch/native-dispatch-warmup/contrasts.csv) expose those limits before extrapolation.

## Related lessons

[Shuffled warmup history](px2-shuffled-caller-warmup.md),
[native call shapes](px2-native-tailcall-comparison.md),
[performance attribution](performance-attribution.md).
