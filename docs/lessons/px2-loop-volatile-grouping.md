# Intermediate volatile writes changed the cost of grouping steps

[Prototype and analysis](../../experiments/proto/loop-volatile-grouping/README.md),
[eight-row CSV](../../experiments/proto/loop-volatile-grouping/results.csv), raw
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

The code-size and proof benefits of a foldable scalar recurrence do not
extrapolate to its version with intermediate volatile writes. Caller bytes
match across grouping before relocation; the callee and remainder bodies
change together. No individual pruning cause, execution-cycle benefit or
verification-time result is established. Final-value equality and emitted
store presence do not count dynamic events or establish complete store
ordering; see [the final-value trap](store-event-versus-final-value.md).
Faults, concurrent observers and device writes remain unmeasured. No product
rule or WK gain follows. [AGENTS.md](../../AGENTS.md) and
[design P2–P4 and Measurement](../design.md) own semantic preservation,
unchanged stock limits and evidence scope; LS owns the lesson index.
