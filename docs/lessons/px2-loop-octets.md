# More grouping had diminishing proof-work returns and more total states

[Prototype and analysis](../../experiments/proto/loop-octets/README.md),
[eight-row CSV](../../experiments/proto/loop-octets/results.csv), raw
`results/proto-loop-octets-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM.

The [four-step control](px2-loop-quartets.md) reduced processed instructions
25–34% relative to paired steps. Extending the same pure recurrence to eight
steps, retaining a 32-bit countdown and 64-bit public arguments, gives a
smaller 11–21% reduction. Source count remains 0–63; eight-step groups are
0–7 and all leftover steps are handled through the 4/2/1 remainder masks. All eight
caller-mask/linkage cases loaded and matched 32,768 native cases, with all
eight remainders and nonzero main groups covered in each case.

LLVM folds each eight-step body to one multiply/add with 64-bit constants
and retains the i32 countdown. The continuing main loop still has five BPF
instructions. The additional four-step tail adds nine more callee slots,
28→37; program slots grow 90→99 and JIT bytes 448→487. Caller bytes match
across grouping before relocation; loaded callee bytes match emitted;
static/global callee pairs match. These facts describe the optimized form,
not an isolated change in loop count or an identified LLVM pass.

Ascending static processed instructions fall 247→220, total/peak states
21/21→20/19 and maximum states per instruction 7→4. Reversed statics
instead process 212→178 while total/peak states rise 16/16→17/17;
their maximum falls 3→2. Independently verified globals process 176→139,
keep 11/11 states and fall 2→1 at the maximum. No stock limit is reached.
The remainder does not erase the processed-work benefit, but lower
processed work and a lower per-instruction maximum do not guarantee fewer
total or peak states. Aggregate counts do not explain individual pruning.

Larger groups keep paying for remainder code while the measured
processed-work reduction diminishes. Code bytes, proof counts and execution
cycles remain separate costs; cycles and verification time were not
measured. Real Linux loops additionally require preservation of intermediate
stores, faults, callbacks, exits and ordering. This pure scalar control
adopts no product rule or WK admission gain.
[AGENTS.md](../../AGENTS.md) and [design P2–P4 and Measurement](../design.md)
own semantic preservation, unchanged stock limits and evidence scope;
LS owns the lesson index.
