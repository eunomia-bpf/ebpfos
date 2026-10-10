# Argument swap keeps private-step verifier work

Swapping the state pointer and sum argument changes generated code without
necessarily changing stock verifier work or stack frames. Equal aggregate
counters do not prove equal verifier paths or execution costs.

The [argument-order prototype](../../experiments/proto/bpf-private-continuation-argument-order/README.md)
pairs `(state,end,cursor,index,sum)` and `(sum,end,cursor,index,state)` at step
sizes 1/4/16/40. Both read private volatile index followed by sum in the caller,
including zero count, retain the same 24-byte continuation, return cursor,
stop at captured end and use direct call ceilings 255/64/16/7. State/result
stores remain. LLVM 18.1.3/BPF v3 ran in one stock Linux 7.1.8 #10 KVM guest
with unchanged budgets.

All measured verifier counters match within pairs. Sizes 1/4/16 admit at
123,852/62,540/112,798 processed instructions, total states 2,766/3,202/4,675,
peak states 246/264/374 and maximum states per instruction 57/28/35. Both forty
forms exhaust work at 1,000,001, total states 32,390, peak states 494 and maximum
states per instruction 52. The failed prefixes supply no eventual-work delta.
Both stop immediately after a record return to the step, with matching final
logged frame values, before independent global recurrence validation and
without a memory rejection. Full path equivalence is unmeasured.

LLVM and BTF retain five arguments, static linkage and four-byte results.
The private pointer moves from parameter index 0 to 4 (BPF R1 to R5), while
sum moves from R5 to R1. Initial moves and final store registers change; larger
steps also change the pointer spill source. BPF entries remain 36 slots; steps remain 36/56 slots.
Frames remain entry 24 bytes and step 8/24, with dispatcher/recurrences zero.
Record bytes remain identical within pairs. Entry JIT size stays 183 bytes;
steps stay 186 at one visit and grow 256→257 at larger admitted sizes.
Native entry size stays 159 bytes; pointer-last steps grow 117→127 or 175→176.

All 32,768 native and 24,576 admitted-BPF final comparisons match across counts
0–255, two recurrence cohorts, two target distributions and four command
patterns. Rejected BPF forms never execute; no timings are measured. The report
and 13 adjacent CSVs cite compressed raw at
`results/proto-bpf-private-continuation-argument-order-20261010/`.

Inspect actual argument allocation, frames and stock counters before assigning
verification savings to parameter position. Snapshot matches do not establish
Linux volatile read/write history, faults, concurrency, lock/IRQ/RCU safety,
independent pointer authority, a compiler rule or WK gain.
[Design Compilation and Verification](../design.md) retain those obligations.
Cycles of the admitted argument orders versus native builds remain a separate
measurement.

Related: [fifth sum argument](px2-fifth-sum-argument-keeps-frame-and-admission.md),
[live values and spills](px2-call-live-value-spills.md).
