# Fifth sum argument keeps private-step frames and admission

Moving the last private state read into a fifth scalar argument need not
reduce a static step's frame or verifier work. Equal total and peak state
counts do not imply equal processed instruction counts.

## What happened

On 2026-10-10 [e1c9f63aa](https://github.com/eunomia-bpf/ebpfos/commit/e1c9f63aa697d4b3a3d705da353076d2695ac312)
published the paired five-argument control; its [saved-run assessment](../history/data/proto-bpf-private-continuation-caller-sum-20261010.md)
preserves the admitted and rejected forms and their execution boundary.

The [caller-sum prototype](../../experiments/proto/archive/loops/bpf-private-continuation-caller-sum/README.md)
pairs step-read and caller-read sum at step sizes 1/4/16/40. Both pass private
state, captured end, previous returned cursor and caller-read index, then
return only the four-byte cursor. Both retain the same 24-byte continuation,
early completion, state/result stores and direct call ceilings 255/64/16/7.
Both read private volatile index followed by sum once per call, including
zero count. The new form moves sum into the caller and passes it as the fifth
eight-byte argument. LLVM 18.1.3/BPF v3 ran in one stock Linux 7.1.8 #10 KVM
guest with unchanged budgets.

Both forms admit at sizes 1/4/16. Caller sum changes processed work from
123,852→123,852, 62,418→62,540 and 112,769→112,798. Total states remain
2,766/3,202/4,675 and peak states 246/264/374; one-visit maximum states per
instruction changes 56→57. Both forty forms exhaust work at 1,000,001,
with total states 32,390 and peak states 494. These failed prefixes supply no
eventual-work comparison. Both fail during contextual checking before
independent global recurrence validation, with no memory rejection. Step-read
forty stops after a record return and command/sum/index updates; caller-read
forty stops immediately after a record return to the step.

LLVM and BTF retain four/five arguments, static linkage and four-byte results.
Caller-read BPF entries grow 35→36 slots; steps shrink 37→36 at one visit and
remain 56 at larger sizes. Larger steps replace the initial sum load with a
register move and reorder the initial cursor move. Entry JIT sizes grow
179→183 bytes; admitted steps shrink 190→186 or 257→256. Frames remain entry
24 bytes and step 8/24, with record dispatcher/recurrences zero. Record bytes
remain identical within pairs. Passing sum changes argument registers and
caller value flow, so a call/read price or one verifier mechanism is not isolated.

All 32,768 native and 24,576 admitted-BPF final comparisons match across counts
0–255, two recurrence cohorts, two target distributions and four command
patterns. Rejected BPF forms never execute; no timings are measured. The report
and 13 adjacent CSVs cite compressed raw at
`results/proto-bpf-private-continuation-caller-sum-20261010/`.

## Root cause

Removing a private callee load changes argument registers and caller value
flow without removing the continuation's stores or the values live across
calls. Actual individual frames stay unchanged; total/peak states stay equal
while processed work changes. The counterexample is observed; explaining a
particular register allocator or verifier mechanism remains an inference.
[Code, frames and counters](../../experiments/proto/archive/loops/bpf-private-continuation-caller-sum/README.md).

## Options and trade-offs

These alternatives are inferred from the paired source. Reading sum inside
the step uses four arguments and slightly less successful verifier work at
four/sixteen visits. Carrying it as argument five preserves admission and
index-before-sum order in this private fixture, reduces some step text, and
enlarges the entry without saving frame storage. Reordering arguments is a
separate register-placement control; increasing the budget changes neither
source effects nor the unchanged stock requirement. General Linux use must
prove the moved read's ordering, fault and concurrency behavior. No measured
runtime clock makes smaller step text a performance win. A generic C++ rule
and whole-image/differential checks remain the effort required by
[Design P2/P3/P4/P9](../../docs/design.md); these private controls supply no such rule.

## Decision and rule location

Measure complete call interfaces and emitted frames before expecting fewer
callee reads to relieve verification or register pressure. Snapshot matches
do not establish Linux volatile read/write history, faults, concurrency,
lock/IRQ/RCU safety, independent pointer authority, a compiler rule or WK gain.
[Design Execution and Verification](../../docs/design.md) retain those obligations.
Swapping state and sum positions while retaining all five arguments is a
separate control for argument register placement.

## Notice it early

Inspect the emitted frame and argument registers before predicting spill
relief. Preserve per-instruction maximum states as well as total/peak states
and processed work. Compare all continuation fields and unchanged inputs in
admitted executions; failed forty-visit prefixes give no completed-work
delta. [Producer extracts](../../experiments/proto/archive/loops/bpf-private-continuation-caller-sum/README.md).

## Related lessons

[Caller index](px2-caller-index-preserves-cursor-return-admission.md),
[live values and spills](px2-call-live-value-spills.md),
[callee visibility](px2-visible-callee-call-boundary.md).
