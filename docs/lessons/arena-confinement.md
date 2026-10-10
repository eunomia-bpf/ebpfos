# Arena acceptance did not prove object memory safety

Arena pointers allowed translations rejected for ordinary typed pointers, but enclosing accesses in an arena does not prove that each access names a valid Linux object or preserves its fault behavior.

## What happened

The [successor retrospective](../history/successor-retrospective.md) records casts used to bypass pointer ALU restrictions. The 2026-10-01 [arena fault probe](../history/toolchain-before-end-state/arena-compat-probes/arena-fault-semantics.md), raw `results/arena-fault-semantics-final-20261001/`, read zero from an unpopulated page and found a store did not persist. The [core study](../history/before-end-state/core-design.md) explicitly limits compatibility to isolation; [4fc6ead1](https://github.com/eunomia-bpf/ebpfos/commit/4fc6ead1) removed arena tiers on 2026-10-06.

On 2026-09-19 [f5b05884](https://github.com/eunomia-bpf/ebpfos/commit/f5b05884) corrected the bounded-memset comment claiming its final-byte arena store proved the dynamic span. That verifier path did not perform a buffer-extent check. The actual length bound was the explicit unsigned R3 comparison mirrored in emitted machine code. Removing the compare as redundant would have removed the only bound. [5bd7f588](https://github.com/eunomia-bpf/ebpfos/commit/5bd7f588) also withdrew arena_bytes/8 as a distinct-node traversal proof. These are different missing object facts under the same confinement-versus-safety trap; no arena cast establishes native bounds or lifetime.

The [September 8 stored-pointer result](https://github.com/eunomia-bpf/ebpfos/blob/a6af0532/results/arena-pointer-storage-20260908-v2/review.md) directly compared three cases in one four-vCPU KVM guest: ordinary array-map pointer dereference rejected, arena dereference without a cast rejected, and the upstream address-space cast admitted/executed with 71 JIT bytes, return 42 and pointed-to word 41→42. The record explicitly states that arena loads still return scalars and casting supplies containment rather than per-object lifetime/authority. This is an actual stock mechanism control, not a compiler-produced BusyBox artifact or permission to blindly cast current_task. Its explicit instructions and separate NET-enabled image remain part of its bounded diagnostic scope.

## Root cause

Inference: pointer arithmetic acceptance was substituted for typed object bounds and native behavior. The observed unpopulated-page behavior is scoped to the probe, not every arena fault case.

## Options and trade-offs

Arena compatibility reduces initial porting effort but changes proof strength and may silently change faults. Hand-written safe components simplify proof while failing automatic Linux compilation. Typed in-place lowerings preserve object semantics and fit P3/P4, at higher compiler/provenance effort. Arena availability is not a measured runtime performance advantage or permission to weaken stock checking.

## Decision and rule location

[Design P3/P4 and Not part of the design](../design.md) excludes arena compatibility tiers; [AGENTS.md](../../AGENTS.md) prohibits type-erasing repairs that hide verifier structure.

## Notice it early

For an admitted access, state whether the verifier proved object bounds or only an address-space condition. Compare missing-page and stale-pointer behavior with native Linux.

## Related lessons

[loaded pointer is scalar](loaded-pointer-is-scalar.md), [fault semantics](fault-semantics.md), [arena free representation](arena-free-representation.md).
