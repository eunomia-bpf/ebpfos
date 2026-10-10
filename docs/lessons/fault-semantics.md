# Admitted faulting reads could return zero

Admission of a typed read does not prove that its fault behavior matches the native source. A recovered zero can make an invalid access appear to work.

## What happened

The original lessons records PTR_TO_BTF_ID loads using the JIT exception table and returning zero on fault. The pinned [execution/core studies](../history/before-end-state/core-design.md) and [user-copy idiom](../idioms/user-copies.md) retain machine and recovery obligations. The 2026-10-01 [arena fault probe](../history/toolchain-before-end-state/arena-compat-probes/arena-fault-semantics.md) independently observed zero and discarded stores on an unpopulated arena page; this is a separate pointer class, not universal proof of all faults.

## Root cause

Inference: stock memory safety and Linux semantic fidelity were being conflated. The recorded JIT recovery mechanism and the source’s exception/fatal behavior are different contracts.

## Options and trade-offs

Using fault-tolerant reads eases acceptance but can change errors and control flow. Adding runtime fallback does not establish static fidelity. Proving valid accesses or faithfully lowering the source exception path costs provenance and section work; single-instruction KOperations need exact fault semantics. That fits P4, with performance measured on the real compiled source rather than assumed from fewer failures.

## Decision and rule location

[Design P4](../design.md) requires original observable behavior; [user-copy idiom](../idioms/user-copies.md) distinguishes source recovery paths.

## Notice it early

Include inaccessible and partially accessible memory in deciding controls. Compare return values, status and partial writes, not just nonfaulting inputs.

## Related lessons

[exception table types](exception-table-types.md), [arena confinement](arena-confinement.md), [copy in staging](copy-in-staging.md).
