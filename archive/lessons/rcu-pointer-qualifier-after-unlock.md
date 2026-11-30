# Ending a local RCU scope revokes a saved pointer's qualifier

Entry protection, local scope ownership and a saved pointer's verifier qualifier are distinct. A pointer can remain readable after a local unlock yet fail an operation requiring a stronger argument contract. Replacing the saved value with a new load can change Linux semantics. [Prototype](../../experiments/proto/archive/native-abi/interrupt-rcu-pointers/analysis.md).

## What happened

On 2026-10-10 commit `61cfccd1` records the real-field controls with Clang 18.1.3/BPF v3 and a GCC 13.3.0 native module on dirty Linux #63.

The [interrupt pointer prototype](../../experiments/proto/archive/native-abi/interrupt-rcu-pointers/analysis.md)
loaded the current task's real `real_parent` through the running kernel's BTF.
The verifier described that field result as `rcu_ptr_task_struct`. When the
component ended its last explicit RCU scope, the saved pointer became
`untrusted_ptr_task_struct`, although its non-sleepable entry still supplied
RCU protection.

Passing that saved pointer to `bpf_task_storage_get` then rejected with
`-EACCES`: `R2 type=untrusted_ptr_ expected=ptr_, trusted_ptr_, rcu_ptr_`.
Loading the field again after unlock produced a new RCU-qualified pointer and
admitted. Calling the helper inside the scope or using only entry protection
also admitted. A scalar read through the saved untrusted pointer admitted,
too: successful field reading is not evidence of permission to pass the
pointer to an operation with a stronger argument contract.

One four-vCPU KVM run executed 12,288 admitted calls with zero data, storage
or depth errors. Native task nesting was 1/2/3; native hard-timer nesting was
0/1/2. The raw-tracepoint wrapper added one level before compiled entry,
and balanced local scopes preserved it. The rejected helper call was never
executed. Exact identity and compressed evidence are in
`results/px3-interrupt-rcu-pointers-20261010-03/`.

## Root cause

The verifier revoked the saved field pointer's RCU qualifier when the last
explicit scope ended, although the entry still protected execution. Its
scalar-read contract differed from the task-storage helper's accepted
argument classes. This is the observed trace/rejection distinction in
`61cfccd1`; it does not diagnose a dangling pointer in the live-parent control.
[Verifier evidence](../../experiments/proto/archive/native-abi/interrupt-rcu-pointers/analysis.md).

## Options and trade-offs

Keeping the helper inside the original scope preserves the tested qualifier
but requires a valid scope/effect placement. Reloading after unlock admits
the control but can observe another parent, so it is not automatically a
source-preserving rewrite. Extending a scope may change context costs and
needs ordering/lifetime reasoning. Ignoring the helper contract would weaken
stock checks. These choices fit P3/P4/P7 only with the original source value
and context preserved; the control establishes no timing benefit. [Design](../../docs/design.md), [component](../../experiments/proto/archive/native-abi/interrupt-rcu-pointers/component.c).

## Decision and rule location

The [prototype](../../experiments/proto/archive/native-abi/interrupt-rcu-pointers/analysis.md)
retains both admitted and rejected uses; no reload rule was added to the
product. The [design](../../docs/design.md) owns typed memory and context fidelity,
while [AGENTS.md](../../AGENTS.md#safety-invariant) preserves stock semantics.

## Notice it early

Track the lifetime qualifier of each saved pointer through local scope
effects, separately from the entry's protection and native counter. Do not
turn the accepted reload control into a compiler rewrite: another field load
can select a changed parent, whereas the original source may require the
earlier value. This test kept parents live and stable; it does not prove
reclamation behavior, arbitrary pointer lifetimes or fault handling.

## Related lessons

[Raw entry nesting](raw-tracepoint-rcu-entry-depth.md), [global scope effects](global-scope-effects.md), [fault semantics](fault-semantics.md), [exported bytecode modes](translated-bytecode-load-modes.md).
