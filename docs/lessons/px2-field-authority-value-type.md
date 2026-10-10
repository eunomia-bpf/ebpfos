# Field permission did not establish stored-value safety

A write contract that checks destination type, offset and width can authorize the right field while failing to verify that the stored value has the pointer type, lifetime and authority required by that field.

## What happened

On 2026-10-10 the prototype lane recorded the following evidence. This lessons lane did not rerun it.

The experimental typed-memory hook admits `*(list->next).prev = 7` when the field
table grants `list_head.prev`; missing or wrong-field tables reject. The admitted
case was never executed. Evidence: calibration 0–3 in
`results/proto-typed-memory-gap-sysfs-20261010/guest-output.tar.gz`.
The hook sees the destination type/offset/width, not the stored-value register or
current subprogram. A field table alone cannot establish the design's typed
memory safety; U owns the model decision, and stock semantics remain required.

## Root cause

The prototype hook did not receive the stored-value register or current subprogram. A matching destination-field table therefore failed to establish the value contract. The admitted calibration was not executed.

## Options and trade-offs

Destination-only tables are easy to check but cannot prove typed pointer stores. A coherent object/value/lifetime contract requires more verifier and compiler design effort and must remain policy-free and upstreamable under the repository’s constraints. Runtime repair or treating integers as trusted pointers would change the static safety goal. No performance conclusion follows from a nonexecuted admitted probe.

## Decision and rule location

[Design Safety](../design.md), [the kernel-write idiom](../idioms/kernel-writes.md) and [AGENTS.md](../../AGENTS.md) own typed safety and unchanged verifier semantics; the U lane owns the memory-model decision. This negative diagnostic supplies no product acceptance rule.

## Notice it early

Include a wrong-value control for an otherwise permitted pointer field, separately from wrong-field and missing-table controls.

## Related lessons

[typed memory model](typed-memory-model.md), [loaded pointer is scalar](loaded-pointer-is-scalar.md), [source census authority](source-census-authority.md).
