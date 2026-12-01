# Field permission did not establish stored-value safety

A write contract that checks destination type, offset and width can authorize the right field while failing to verify that the stored value has the pointer type, lifetime and authority required by that field.

The [October15 publication-input check](../archive/experiments/u-imports/pointer-publication-20261015/analysis.md)
also distinguishes compare-exchange's desired value from its expected word.
The initial compiler requirement misclassified an expected-only comparison
as publication; the valid host counterexample fails that candidate. Only the
unchanged desired formal may acquire the checked trusted-or-NULL input
requirement. A NULL caller verifies the unchanged cache body, while its real
task-field caller still rejects untrusted provenance. Largest ownership17
retains1 admission and the two cache loads gain0; no original executes. Field
permission, pointer representation and a live producer remain separate.

## What happened

On 2026-10-10 the prototype workstream recorded the following evidence. This lessons workstream did not rerun it.

The experimental typed-memory hook admits `*(list->next).prev = 7` when the field
table grants `list_head.prev`; missing or wrong-field tables reject. The admitted
case was never executed. Evidence: calibration 0–3 in
`results/proto-typed-memory-gap-sysfs-20261010/guest-output.tar.gz`.
The hook sees the destination type/offset/width, not the stored-value register or
current subprogram. A field table alone cannot establish the design's typed
memory safety; U owns the model decision, and stock semantics remain required.

The same destination-only gap recurred in U's 2026-10-10 [84fbdb97 control](https://github.com/eunomia-bpf/ebpfos/commit/84fbdb97): allowed-field scalar `7` admitted in six processed instructions, while missing/wrong-field controls rejected. All writes were load-only and the unsafe program was never executed. The candidate hook lacked both the value register and current subprogram, refused multi-function writers, and was reversed from the shared kernel tree. Walked BTF destinations also lacked a proved lifetime. See [the report](../../tests/typed-kernel-memory/README.md) and `results/u-typed-memory-20261010.tar.gz`. Four of five distinct real bodies admitted in this diagnostic supplies zero landed WK gain.

## Root cause

The prototype hook did not receive the stored-value register or current subprogram. A matching destination-field table therefore failed to establish the value contract. The admitted calibration was not executed.

## Options and trade-offs

Destination-only tables are easy to check but cannot prove typed pointer stores. A coherent object/value/lifetime contract requires more verifier and compiler design effort and must remain policy-free and upstreamable under the repository’s constraints. Runtime repair or treating integers as trusted pointers would change the static safety goal. No performance conclusion follows from a nonexecuted admitted probe.

## Decision and rule location

[Design Safety](../../docs/design.md), [the kernel-write idiom](../history/idioms/kernel-writes.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own typed safety and unchanged verifier semantics; the U workstream owns the memory-model decision. This negative diagnostic supplies no product acceptance rule.

## Notice it early

Include a wrong-value control for an otherwise permitted pointer field, separately from wrong-field and missing-table controls.

## Related lessons

[typed memory model](typed-memory-model.md), [loaded pointer is scalar](loaded-pointer-is-scalar.md), [source census authority](source-census-authority.md).
