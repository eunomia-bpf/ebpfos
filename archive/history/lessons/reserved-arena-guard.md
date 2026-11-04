# An arena reservation was not a trapping guard page

Reserving an arena page stops allocation into it but does not necessarily make accesses trap as a native guard page would.

## What happened

The 2026-10-01 [reserved-page probe](../toolchain-before-end-state/arena-compat-probes/arena-reserved-page.md), raw `results/arena-reserved-page-20261001/`, records reserve success, zero returned by read/store-then-read, failed allocation at the reserved page and a neighboring allocatable page storing 41. It is one two-page four-vCPU KVM case with a real volatile store/load, not proof of every fault path.

## Root cause

The report directly distinguishes reservation’s allocation semantics from trapping access semantics. Inference: guard terminology suggested a stronger protection than the tested mechanism supplied.

## Options and trade-offs

Reservation is cheap allocation bookkeeping but cannot stand in for typed bounds checking. Adding a runtime guard test would change the admission model and add cost. Genuine static object bounds and faithful fault handling require compiler/provenance effort and fit P3/P4. The current design retires arena compatibility; this probe remains useful evidence of why isolation was insufficient.

## Decision and rule location

[Design Verification and Not part of the design](../../../docs/design.md) requires static typed access and excludes arena tiers.

## Notice it early

Exercise read and write, not just allocation failure, when testing a claimed guard. State whether the protection is allocation exclusion, confinement or object bounds.

## Related lessons

[arena confinement](arena-confinement.md), [fault semantics](../../lessons/fault-semantics.md), [btf datasec pointer](../../lessons/btf-datasec-pointer.md).
