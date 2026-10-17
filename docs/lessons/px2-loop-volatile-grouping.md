# Intermediate volatile writes changed the cost of grouping steps

Proof-work and code-size benefits from a foldable scalar recurrence cannot be extrapolated to a Linux loop with observable intermediate effects. Retaining a volatile field write after every step prevents group-wide arithmetic folding and can reverse a grouping benefit while reducing state counts.

## What happened

On 2026-10-10 [6745f674](https://github.com/eunomia-bpf/ebpfos/commit/6745f674) published the
[Prototype and analysis](../../experiments/proto/archive/loops/loop-volatile-grouping/README.md),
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

## Root cause

The code-size and proof benefits of a foldable scalar recurrence do not
extrapolate to its version with intermediate volatile writes. Caller bytes
match across grouping before relocation; the callee and remainder bodies
change together. Retained IR/BPF store sites and original recurrence constants establish that group-wide folding disappeared. No individual pruning cause is isolated.

## Options and trade-offs

Folding a pure recurrence produces compact arithmetic, but folding away these source volatile writes would change its observable behavior. Retaining them preserves emitted effects and adds substantial code/proof work: thirty-two-step JIT text is 57.4% larger here. Smaller groups reduce processed work in this fixture while keeping more total/peak states; choosing only one counter misses the trade-off. Outlining steps could reduce duplication but would add calls and needs its own control. Full Linux fidelity also requires faults, observers and ordering, beyond final values and static store presence. These choices fit [Design P2–P4/Measurement](../design.md) and keep stock limits unchanged. No speed comparison or universal grouping threshold is established.

## Decision and rule location

No execution-cycle benefit or
verification-time result is established. Final-value equality and emitted
store presence do not count dynamic events or establish complete store
ordering; see [the final-value trap](store-event-versus-final-value.md).
Faults, concurrent observers and device writes remain unmeasured. No product
rule or WK gain follows. [AGENTS.md](../../AGENTS.md) and
[design P2–P4 and Measurement](../design.md) own semantic preservation,
unchanged stock limits and evidence scope; the prototype adds no product lowering.

## Notice it early

Compare pure and effectful source variants, inspect every volatile IR/BPF store and recurrence constant, and retain zero-count sentinel controls. Separate dynamic-event/order evidence from final-value equality and static store counts. Report public-dump relocation differences honestly rather than requiring impossible equality with unrelocated objects.

## Related lessons

[Common-bound grouping](px2-loop-wide-grouping.md), [map-load dump representation](px2-map-load-dump.md), [events versus final values](store-event-versus-final-value.md), [volatile-load summaries](volatile-load-effect-summary.md), [Linux memory model](typed-memory-model.md).
