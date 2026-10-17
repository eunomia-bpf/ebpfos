# Retaining both loops did not give larger groups a uniform proof benefit

Larger step groups can reduce the main iteration bound without uniformly reducing stock verifier work. Even with both compiled loops retained at the same source bound, caller ordering and linkage change the measured result, and lower processed work can coexist with more states.

## What happened

On 2026-10-10 [5486f4a3](https://github.com/eunomia-bpf/ebpfos/commit/5486f4a3) published the
[Prototype and analysis](../../experiments/proto/archive/loops/loop-wide-grouping/README.md),
[eight-row CSV](../../experiments/proto/archive/loops/loop-wide-grouping/results.csv), raw
`results/proto-loop-wide-grouping-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM.

The [0–63 grouping control](px2-loop-thirtytwo.md) eliminated the
thirty-two-step loop while retaining the sixteen-step loop. The subsequent
[bound-widening control](px2-loop-thirtytwo-wide.md) restored iteration,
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

Comparing at a common bound with both backward jumps retained costs another KVM control but removes the earlier loop-elimination confound. Choosing larger groups uniformly would mispredict ascending static proof work here and add nine callee slots/39 JIT bytes. Choosing by caller order/linkage requires actual measurement and still gives no generic pruning argument. Any Linux transformation must retain every defined step and intermediate store, fault, callback, exit and ordering effect; this pure recurrence is not that proof. Ordinary optimization and unchanged stock limits fit [Design P2–P4/P9/Measurement](../design.md). Neither fewer states nor fewer processed instructions establishes lower runtime or verification time.

## Decision and rule location

Cycles and verification time were not
measured. This pure scalar fixture establishes no generic transformation
of stores, faults, callbacks, exits or ordering in Linux loops and no WK
gain. [AGENTS.md](../../AGENTS.md) and
[design P2–P4 and Measurement](../design.md) own semantic preservation,
unchanged stock limits and evidence scope; the control implements no product rule.

## Notice it early

Hold count semantics, caller masks and inputs fixed, then inspect optimized IR and actual backward jumps. Report processed work, total/peak states and maximum states per instruction separately for each linkage/order. Check code size independently; an aggregate verifier counter cannot identify an individual pruning cause.

## Related lessons

[Optional loop removal](px2-loop-thirtytwo.md), [widening restores iteration](px2-loop-thirtytwo-wide.md), [volatile step effects](px2-loop-volatile-grouping.md), [sixteen-step reversal](px2-loop-sixteen.md), [global caller bounds](px2-global-loop-caller-bounds.md).
