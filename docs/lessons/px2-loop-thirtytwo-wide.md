# An extra count bit restored iteration and increased proof work

[Prototype and analysis](../../experiments/proto/loop-thirtytwo-wide/README.md),
[eight-row CSV](../../experiments/proto/loop-thirtytwo-wide/results.csv), raw
`results/proto-loop-thirtytwo-wide-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM.

The [preceding control](px2-loop-thirtytwo.md) eliminated a thirty-two-step
source loop whose main count was 0–1. Keeping the group size and source
unroll pragma, but permitting counts 0–127, restores an i32 countdown
bounded 0–3. Wide caller masks add bit 64 to each original mask; the callee
mask changes 63→127. The narrow optimized callee has six selects, no PHIs
or IR branches and no BPF backward jump. The wider callee has five selects,
i64/i32/i64 PHIs, two IR branches and one backward jump. Its continuing
main iteration uses five BPF instructions with the same folded recurrence
constants; restoring the loop adds four callee slots, 51→55.

All eight programs load and match 65,536 native comparisons. Identical raw
inputs are interpreted using each variant's count semantics. Each wide
case reaches count 127, includes 4,096 counts above 63 and exercises group
counts 0/1/2/3 on 3,584/512/3,584/512 comparisons. This establishes that the
restored extra iterations execute in the test, beyond compiler diagnostics.

Ascending static processed instructions increase 186→280 (50.5%),
total/peak states 17/16→26/24, with maximum states per instruction still
four. Reversed statics increase 165→212 (28.5%), states 15/15→19/17 and
maximum one→four. Independently verified globals increase 124→141 (13.7%),
states 10/10→13/13 and reported maximum zero→one. Whole-program slots grow
113→117 and JIT bytes 556→565. No stock limit is reached. Static/global
callee and caller pairs match before relocation; narrow/wide pairs differ;
loaded callee bytes match emitted.

A fixed step-group size does not imply a fixed loop representation or proof
cost. The extra count bit crosses the at-most-one-iteration boundary and
adds 14–51% processed work here despite only nine extra JIT bytes. Caller
ordering still matters for statics. The workload, caller ranges and callee
bound vary together; these counts identify neither an individual pruning
decision nor the relative cost of sixteen/thirty-two groups at a common
wider bound. Cycles and verification time were not measured. Pure scalar
comparisons do not justify transformations of intermediate stores, faults,
callbacks, exits or ordering in Linux loops. No product rule or WK gain
follows. [AGENTS.md](../../AGENTS.md) and
[design P2–P4 and Measurement](../design.md) own semantic preservation,
unchanged stock limits and evidence scope; LS owns the lesson index.
