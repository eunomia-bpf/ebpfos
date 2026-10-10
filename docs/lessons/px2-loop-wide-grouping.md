# Retaining both loops did not give larger groups a uniform proof benefit

[Prototype and analysis](../../experiments/proto/loop-wide-grouping/README.md),
[eight-row CSV](../../experiments/proto/loop-wide-grouping/results.csv), raw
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

Retaining both loops removes loop elimination from this comparison, yet
larger groups still have a mixed proof cost depending on caller ordering
and linkage. Fewer processed instructions can coexist with more states
or a higher per-instruction maximum. These aggregate counts identify no
individual pruning decision; grouping, folded arithmetic and remainder
control flow still vary together. Cycles and verification time were not
measured. This pure scalar fixture establishes no generic transformation
of stores, faults, callbacks, exits or ordering in Linux loops and no WK
gain. [AGENTS.md](../../AGENTS.md) and
[design P2–P4 and Measurement](../design.md) own semantic preservation,
unchanged stock limits and evidence scope; LS owns the lesson index.
