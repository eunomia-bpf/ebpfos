# More grouping had diminishing proof-work returns and more total states

Grouping more pure recurrence steps can reduce processed verifier instructions without reducing every state count. The extra remainder paths also keep increasing code, so a smaller main loop bound is only one part of the cost.

## What happened

On 2026-10-10 [dbd0da09](https://github.com/eunomia-bpf/ebpfos/commit/dbd0da09) published the
[Prototype and analysis](../../experiments/proto/archive/loops/loop-octets/analysis.md),
[eight-row CSV](../../experiments/proto/archive/loops/loop-octets/results.csv), raw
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

## Root cause

Grouping reduces the main iteration count and folds arithmetic while remainder handling adds paths and bytes. The reversed static case demonstrates that fewer processed instructions and a lower local state maximum can coexist with more total/peak states. The actual state-pruning mechanism is unestablished; the statistics alone do not locate it.

## Options and trade-offs

Larger groups keep paying for remainder code while the measured
processed-work reduction diminishes. Code bytes, proof counts and execution
cycles remain separate costs; cycles and verification time were not
measured. Real Linux loops additionally require preservation of intermediate
stores, faults, callbacks, exits and ordering. This pure scalar control
adopts no product rule or WK admission gain.
[CONTRIBUTING.md](../../CONTRIBUTING.md) and [design P2–P4 and Measurement](../../docs/design.md)
own semantic preservation, unchanged stock limits and evidence scope;
LS owns the lesson index.

Four steps retain smaller remainder code; eight save additional proof work here but add nine callee slots and 39 JIT bytes. Both preserve this closed unsigned scalar recurrence. Applying grouping to Linux iterations requires a compiler argument preserving every intermediate effect and ordering, with substantially more effort than changing this fixture. Static/global caller controls are necessary to see the cost trade-off; stock limits stay unchanged and runtime performance remains unmeasured. This fits P2–P4 as a bounded diagnostic, not a product rule.

## Decision and rule location

The prototype retains processed work, state counters, final bytecode and JIT size separately. [Design Verification/Performance/Measurement](../../docs/design.md) owns those distinct objectives; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged stock checks and measured scope.

## Notice it early

Compare the full statistic vector and remainder coverage, not only main group count. Include zero groups, every remainder, both caller-mask orders and independent global validation. Measure cycles or elapsed verification separately before claiming speed.

## Related lessons

[Quartet grouping](px2-loop-quartets.md), [sixteen-step reversal](px2-loop-sixteen.md), [caller-context bounds](px2-shared-call-loop-bounds.md), [pairing](px2-loop-pairing.md).
