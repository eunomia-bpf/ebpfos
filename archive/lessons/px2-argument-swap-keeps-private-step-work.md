# Argument swap keeps private-step verifier work

Swapping the state pointer and sum argument changes generated code without
necessarily changing stock verifier work or stack frames. Equal aggregate
counters do not prove equal verifier paths or execution costs.

## What happened

On 2026-10-10 [89fa8d7d0](https://github.com/eunomia-bpf/ebpfos/commit/89fa8d7d06906a6454a6c06a9121e9fd66e371b9)
published the paired controls below. The producer's thirteen CSVs retain
admission, signatures, code, frames and final-result checks.

The [argument-order prototype](../../experiments/proto/archive/loops/bpf-private-continuation-argument-order/README.md)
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
[Design Compilation and Verification](../../docs/design.md) retain those obligations.
Cycles of the admitted argument orders versus native builds remain a separate
measurement.

## Root cause

Observed parameter allocation changes initial moves and spill sources, while
the same private object, bounds and repeated validation remain. Matching
counters establish no measured work saving; assigning their equality to one
particular verifier path would be inference. Both rejected prefixes end at
the budget before independent recurrence checking. A successful loader's
retained errno 22 is incidental when its return is zero.
[Actual counters and code](../../experiments/proto/archive/loops/bpf-private-continuation-argument-order/README.md).

## Options and trade-offs

The inferred compiler options are pointer-first, pointer-last, or an interface
chosen from the actual caller's live values. These two orders preserve the
fixture's reads/stores and five physical arguments; neither saves stock work
or frames here. Pointer-last increases some JIT/native text. Selecting it by
register position alone reduces design effort but supplies no performance
evidence. Measuring generated code and admitted execution costs more effort
and is required before selecting an optimization. Eliminating the private
state or volatile reads would change the question and needs a source-effects
proof. [Design P1/P3/P4 and Performance](../../docs/design.md) retain Linux semantics,
ordinary verifier checks and measured cost. No arbitrary cap or budget increase
repairs the forty-visit rejection.

## Decision and rule location

The [prototype](../../experiments/proto/archive/loops/bpf-private-continuation-argument-order/README.md)
retains both physical interfaces. No product ABI preference follows; the
existing [compilation/verification design](../../docs/design.md) owns the obligations.
The later cycle comparison is a separate experiment.

## Notice it early

Inspect LLVM/BTF signatures, entry/step frames and actual loaded code. Compare
all stock counters and retain the rejection prefix rather than extrapolating
eventual work. Keep final snapshots separate from volatile-event histories
and loader return separate from stale errno. [Thirteen key tables](../../experiments/proto/archive/loops/bpf-private-continuation-argument-order/README.md).

## Related lessons

[Fifth sum argument](px2-fifth-sum-argument-keeps-frame-and-admission.md),
[live values and spills](px2-call-live-value-spills.md).
