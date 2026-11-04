# Packing private progress loses admission even at one visit

Removing another private continuation read by carrying index with cursor can
make verification much more expensive. A compact native interface does not
establish a cheap BPF verification interface.

## What happened

On 2026-10-10 [1a99dc772](https://github.com/eunomia-bpf/ebpfos/commit/1a99dc772)
published the paired control, code comparison and complete load results.
The [packed-progress prototype](../../experiments/proto/archive/loops/bpf-private-continuation-packed-progress/README.md)
pairs cursor-only and packed returns at step sizes 1/4/16/40. Both callers pass
captured end and previous cursor and keep a 24-byte private continuation.
The packed form also passes index, initially zero, then receives it in the
high half of an eight-byte return with cursor in the low half. It removes the
private volatile index read but retains state/result stores, final publication,
early completion and direct static call ceilings 255/64/16/7. LLVM 18.1.3/BPF v3
ran in one stock Linux 7.1.8 #10 KVM guest with unchanged budgets.

Cursor-only controls admit at 68,460/62,246/112,768 processed instructions for
sizes 1/4/16. Every packed form reaches the 1,000,001-instruction work limit;
both forty-visit forms reject. No pair has a completed-work difference.
All failures occur during contextual checking before independent global
recurrence validation, with no memory rejection. First packing/unpacking
excerpts preserve exact cursor/index values 1/255, 4/252, 16/240 and 40/216
at the next step call. Useful values surviving those logged paths do not
establish eventual admission or identify why exploration expands elsewhere.
These excerpts are verifier paths, not execution traces.

Both LLVM and BTF retain three versus four arguments and four- versus
eight-byte results, with static step linkage. Packed BPF entries grow from
34 to 41 slots and steps from 37 to 40 or 57 to 60. Frames remain 24 bytes for
entries and 8/24 for steps; record dispatch bytes remain identical within
pairs. Meanwhile packed native entries shrink 151→148 bytes and steps
128→118 or 194→176. Packing, unpacking, an additional scalar argument and
register allocation all change, so this is not one opcode's cost or an
identified verifier pruning mechanism.

All 32,768 native final comparisons match across counts 0–255, two recurrence
cohorts, two target distributions and four walk patterns. The admitted cursor
forms also match 12,288 BPF comparisons. Packed BPF forms never execute;
no packed JIT size or timing is measured. The report and 14 adjacent CSVs cite
compressed raw at `results/proto-bpf-private-continuation-packed-progress-20261010/`.

## Root cause

Observed: adding index transport changes the scalar arguments, return width
and caller/callee value flow together. Inference: this changes contextual
exploration, but the retained counters and selected paths do not identify a
pruning mechanism. Exact values on those paths cannot establish all explored
states remain cheap. [Counter and path evidence](../../experiments/proto/archive/loops/bpf-private-continuation-packed-progress/README.md).

## Options and trade-offs

These design alternatives are inferred. Cursor-only transport retains the
three measured smaller admissions but still reloads private index. Packing
both values removes another read and reduces native code, yet grows BPF
code and loses all measured smaller admissions. Separate scalar transport
or a smaller packed return could change exploration again, but needs its
own controls; it has no result in this fixed run. No option authorizes
deleting Linux volatile reads based on final state alone. A bounded runtime
step must preserve effects and resume state while meeting the unchanged
stock budget, as required by [Design Execution and Verification](../../docs/design.md).

Increasing the budget or hiding call/loop structure would violate
[AGENTS.md Safety](../../AGENTS.md). Measuring admitted whole forms costs
compiler and KVM effort but is required before selecting a product lowering;
smaller native code supplies no BPF speed or admission estimate here.

## Decision and rule location

Keep this as a rejected fixture representation, recorded in the
[prototype](../../experiments/proto/archive/loops/bpf-private-continuation-packed-progress/README.md),
not a compiler rule. The failed BPF forms never run. Source-effect preservation,
termination and stock checking remain design obligations; no public pointer
contract, new budget or WK gain follows.

## Notice it early

Measure the entire progress representation and its emitted caller/callee code.
Less native code, fewer private reads and exact values on selected verifier
paths can coexist with lost admission. This synthetic final-state comparison
does not justify removing a Linux volatile read or establish read/write history,
faults, concurrency, lock/IRQ/RCU continuation safety, independent pointer
authority, a compiler rule or WK gain. [Design Execution and Verification](../../docs/design.md)
retain those obligations.

## Related lessons

Related: [carried cursor](px2-carried-cursor-reduces-work-with-larger-code.md),
[scalar end](px2-scalar-end-restores-private-sixteen-visit-admission.md).
