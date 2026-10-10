# Ending a local RCU scope revokes a saved pointer's qualifier

The [interrupt pointer prototype](../../experiments/proto/interrupt-rcu-pointers/README.md)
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

Track the lifetime qualifier of each saved pointer through local scope
effects, separately from the entry's protection and native counter. Do not
turn the accepted reload control into a compiler rewrite: another field load
can select a changed parent, whereas the original source may require the
earlier value. This test kept parents live and stable; it does not prove
reclamation behavior, arbitrary pointer lifetimes or fault handling.
