# Retaining both loops did not give larger groups a uniform proof benefit

Larger step groups can reduce the main iteration bound without uniformly reducing stock verifier work. Even with both compiled loops retained at the same source bound, caller ordering and linkage change the measured result, and lower processed work can coexist with more states.

## What happened

On 2026-10-10 [5486f4a3](https://github.com/eunomia-bpf/ebpfos/commit/5486f4a3) published the
[Prototype and analysis](../../experiments/proto/archive/loops/loop-wide-grouping/analysis.md),
[eight-row CSV](../../experiments/proto/archive/loops/loop-wide-grouping/results.csv), raw
`results/proto-loop-wide-grouping-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM.

The [0–63 grouping control](px2-loop-thirtytwo.md) eliminated the
thirty-two-step loop while retaining the sixteen-step loop. The subsequent
[bound-widening control](px2-loop-thirtytwo.md#px2-loop-thirtytwo-wide) restored iteration,
but varied the workload and caller ranges. This comparison fixes both
callees at 0–127 and uses identical wider caller masks and raw inputs.
Both optimized functions retain i64/i32/i64 PHIs, two IR branches, an i32
countdown and one BPF backward jump. Each continuing main iteration uses
five BPF instructions. LLVM folds the group arithmetic in both functions;
the added sixteen-step remainder branch costs nine slots.

All eight programs load and match 65,536 native comparisons. Every case
reaches count 127, covers all thirty-two remainders and includes 4,096
counts above 63. Sixteen-step cases execute all group counts 0–7;
thirty-two-step cases execute all counts 0–3. Caller bytes match across
grouping before relocation; static/global callee and caller pairs match;
loaded callee bytes match emitted.

Ascending static processed instructions rise 275→280 (1.8%), total/peak
states 25/25→26/24, maximum states per instruction stays four. Reversed
statics fall 233→212 (9.0%), total/peak states 19/19→19/17, but maximum
rises three→four. Independently verified globals fall 152→141 (7.2%),
total/peak states rise 12/12→13/13 and maximum stays one. Callee slots grow
46→55, program slots 108→117 and JIT bytes 526→565. No stock limit is reached.

## Root cause

Retaining both loops removes loop elimination from this comparison, yet
larger groups still have a mixed proof cost depending on caller ordering
and linkage. Fewer processed instructions can coexist with more states
or a higher per-instruction maximum. These aggregate counts identify no
individual pruning decision; grouping, folded arithmetic and remainder
control flow still vary together.

## Options and trade-offs

Comparing at a common bound with both backward jumps retained costs another KVM control but removes the earlier loop-elimination confound. Choosing larger groups uniformly would mispredict ascending static proof work here and add nine callee slots/39 JIT bytes. Choosing by caller order/linkage requires actual measurement and still gives no generic pruning argument. Any Linux transformation must retain every defined step and intermediate store, fault, callback, exit and ordering effect; this pure recurrence is not that proof. Ordinary optimization and unchanged stock limits fit [Design P2–P4/P9/Measurement](../../docs/design.md). Neither fewer states nor fewer processed instructions establishes lower runtime or verification time.

## Decision and rule location

Cycles and verification time were not
measured. This pure scalar fixture establishes no generic transformation
of stores, faults, callbacks, exits or ordering in Linux loops and no WK
gain. [CONTRIBUTING.md](../../CONTRIBUTING.md) and
[design P2–P4 and Measurement](../../docs/design.md) own semantic preservation,
unchanged stock limits and evidence scope; the control implements no product rule.

## Notice it early

Hold count semantics, caller masks and inputs fixed, then inspect optimized IR and actual backward jumps. Report processed work, total/peak states and maximum states per instruction separately for each linkage/order. Check code size independently; an aggregate verifier counter cannot identify an individual pruning cause.

## Related lessons

[Optional loop removal](px2-loop-thirtytwo.md), [widening restores iteration](px2-loop-thirtytwo.md#px2-loop-thirtytwo-wide), [volatile step effects](px2-loop-wide-grouping.md#px2-loop-volatile-grouping), [sixteen-step reversal](px2-loop-sixteen.md), [global caller bounds](px2-global-loop-caller-bounds.md).

<a id="px2-loop-volatile-grouping"></a>

<a id="px2-loop-volatile-grouping-intermediate-volatile-writes-changed-the-cost-of-grouping-steps"></a>

# Intermediate volatile writes changed the cost of grouping steps

Proof-work and code-size benefits from a foldable scalar recurrence cannot be extrapolated to a Linux loop with observable intermediate effects. Retaining a volatile field write after every step prevents group-wide arithmetic folding and can reverse a grouping benefit while reducing state counts.

<a id="px2-loop-volatile-grouping-what-happened"></a>

## What happened

On 2026-10-10 [6745f674](https://github.com/eunomia-bpf/ebpfos/commit/6745f674) published the
[Prototype and analysis](../../experiments/proto/archive/loops/loop-volatile-grouping/analysis.md),
[eight-row CSV](../../experiments/proto/archive/loops/loop-volatile-grouping/results.csv), raw
`results/proto-loop-volatile-grouping-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM.

The [pure scalar control](px2-loop-wide-grouping.md) folded each group of
sixteen/thirty-two recurrence steps to one multiply/add. Adding a volatile
64-bit field write after every step prevents that group-wide folding.
LLVM retains 31/63 volatile store sites (main body plus remainder bodies),
and BPF has the same numbers of 64-bit stores. Every recurrence multiply
and add retains its original single-step constant. Both i32 countdowns and
backward jumps remain. Continuing main iterations require 51/99 BPF
instructions, rather than five in the pure control. Effectful remainder
paths have zero IR selects and 10/12 branches.

All eight programs load and match 65,536 native comparisons of the result,
final field value and unchanged inputs. Every case reaches count 127,
includes counts above 63, covers every remainder/main group count and
includes 552 zero-count comparisons retaining the initial field sentinel.
The native fixture also makes a volatile write after every step.

Grouping sixteen→thirty-two now increases processed instructions in every
pair: ascending static 1,108→1,237 (11.6%), reversed static 899→962 (7.0%),
independent global 519→524 (1.0%). Total/peak states fall respectively
28/26→25/24, 21/20→19/17 and 14/14→12/12. Maximum states per instruction
stay four for statics and fall three→one for globals. Callee slots grow
123→224, program slots 185→286 and JIT bytes 993→1,563 (57.4%).
No stock limit is reached. Fewer states do not imply less processed work.

<a id="px2-loop-volatile-grouping-root-cause"></a>

## Root cause

The code-size and proof benefits of a foldable scalar recurrence do not
extrapolate to its version with intermediate volatile writes. Caller bytes
match across grouping before relocation; the callee and remainder bodies
change together. Retained IR/BPF store sites and original recurrence constants establish that group-wide folding disappeared. No individual pruning cause is isolated.

<a id="px2-loop-volatile-grouping-options-and-trade-offs"></a>

## Options and trade-offs

Folding a pure recurrence produces compact arithmetic, but folding away these source volatile writes would change its observable behavior. Retaining them preserves emitted effects and adds substantial code/proof work: thirty-two-step JIT text is 57.4% larger here. Smaller groups reduce processed work in this fixture while keeping more total/peak states; choosing only one counter misses the trade-off. Outlining steps could reduce duplication but would add calls and needs its own control. Full Linux fidelity also requires faults, observers and ordering, beyond final values and static store presence. These choices fit [Design P2–P4/Measurement](../../docs/design.md) and keep stock limits unchanged. No speed comparison or universal grouping threshold is established.

<a id="px2-loop-volatile-grouping-decision-and-rule-location"></a>

## Decision and rule location

No execution-cycle benefit or
verification-time result is established. Final-value equality and emitted
store presence do not count dynamic events or establish complete store
ordering; see [the final-value trap](store-event-versus-final-value.md).
Faults, concurrent observers and device writes remain unmeasured. No product
rule or WK gain follows. [CONTRIBUTING.md](../../CONTRIBUTING.md) and
[design P2–P4 and Measurement](../../docs/design.md) own semantic preservation,
unchanged stock limits and evidence scope; the prototype adds no product lowering.

<a id="px2-loop-volatile-grouping-notice-it-early"></a>

## Notice it early

Compare pure and effectful source variants, inspect every volatile IR/BPF store and recurrence constant, and retain zero-count sentinel controls. Separate dynamic-event/order evidence from final-value equality and static store counts. Report public-dump relocation differences honestly rather than requiring impossible equality with unrelocated objects.

<a id="px2-loop-volatile-grouping-related-lessons"></a>

## Related lessons

[Common-bound grouping](px2-loop-wide-grouping.md), [map-load dump representation](px2-map-load-dump.md), [events versus final values](store-event-versus-final-value.md), [volatile-load summaries](volatile-load-effect-summary.md), [Linux memory model](typed-memory-model.md).
