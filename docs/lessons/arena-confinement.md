# Arena acceptance did not prove object memory safety

Arena pointers allowed translations rejected for ordinary typed pointers, but enclosing accesses in an arena does not prove that each access names a valid Linux object or preserves its fault behavior.

## What happened

The [successor retrospective](../history/successor-retrospective.md) records casts used to bypass pointer ALU restrictions. The 2026-10-01 [arena fault probe](../history/toolchain-before-end-state/arena-compat-probes/arena-fault-semantics.md), raw `results/arena-fault-semantics-final-20261001/`, read zero from an unpopulated page and found a store did not persist. The [core study](../history/before-end-state/core-design.md) explicitly limits compatibility to isolation; [4fc6ead1](https://github.com/eunomia-bpf/ebpfos/commit/4fc6ead1) removed arena tiers on 2026-10-06.

On 2026-09-19 [f5b05884](https://github.com/eunomia-bpf/ebpfos/commit/f5b05884) corrected the bounded-memset comment claiming its final-byte arena store proved the dynamic span. That verifier path did not perform a buffer-extent check. The actual length bound was the explicit unsigned R3 comparison mirrored in emitted machine code. Removing the compare as redundant would have removed the only bound. [5bd7f588](https://github.com/eunomia-bpf/ebpfos/commit/5bd7f588) also withdrew arena_bytes/8 as a distinct-node traversal proof. These are different missing object facts under the same confinement-versus-safety trap; no arena cast establishes native bounds or lifetime.

The [September 8 stored-pointer result](https://github.com/eunomia-bpf/ebpfos/blob/a6af0532/results/arena-pointer-storage-20260908-v2/review.md) directly compared three cases in one four-vCPU KVM guest: ordinary array-map pointer dereference rejected, arena dereference without a cast rejected, and the upstream address-space cast admitted/executed with 71 JIT bytes, return 42 and pointed-to word 41→42. The record explicitly states that arena loads still return scalars and casting supplies containment rather than per-object lifetime/authority. This is an actual stock mechanism control, not a compiler-produced BusyBox artifact or permission to blindly cast current_task. Its explicit instructions and separate NET-enabled image remain part of its bounded diagnostic scope.

The [whole aggregate-pointer fixture](https://github.com/eunomia-bpf/ebpfos/blob/425b82456be4c334b45045bae93c21fdfa394509/tests/aggregate-pointer-identity/README.md), inherited by the October 1 cleanup, recorded N_retag as accepted: a helper result outside the copied-pointer origin was passed through addr_space_cast, and the pinned verifier permitted it. It reported this result rather than asserting a rejection the consumer did not supply. On the same loaded positive program, P_null returned 65 and P_nonnull 130 from independently checked pointer words; removing the cast rejected the scalar dereference. Three KVM mutations changed the pointee, omitted the first dereference or converted the no-cast negative; each invalidated the oracle as expected. Raw: `results/aggregate-pointer-identity-kvm-20260919/` and `results/agg-mut{A,B,C}-kvm-20260919/`. These hand-built four-vCPU diagnostics were not production compiler output or BusyBox execution. The [October 1 K delta](https://github.com/eunomia-bpf/ebpfos/blob/554d10ef3b23855b2509b8b05cb8946f600d1532/configs/KERNEL-DELTA.md) independently bounds the retained substrate, and the all-eBPF design later removed arena compatibility.

On September 10 [7cbe943c's task record](https://github.com/eunomia-bpf/ebpfos/blob/7cbe943c87d07d9901335b8f00e8ea09814a74e4/docs/implementation.md) says a slot-1 runtime-load re-encoding attempt was reverted: its v2 compiler run reached a scalar load/dereference at instruction 108598, and the raw runtime image did not meet the arena contract. It reports restored BPF byte identity with the preceding request, so the older failure remained the baseline. This commit contains the task description and a separate slab-bound change, not the reverted loader/packer patch or a retained v2 serial stream; the attempt and reversion are attributed rather than independently reconstructed here. The [later proposal](https://github.com/eunomia-bpf/ebpfos/commit/79ee9467045202a5621f05a03767c3b730953628) distinguishes a complete map/offset/cast representation change from that failed local re-encoding. Neither supplies an object-safety proof.

## Root cause

Inference: pointer arithmetic acceptance was substituted for typed object bounds and native behavior. The observed unpopulated-page behavior is scoped to the probe, not every arena fault case.

The fixture states that the pinned cast was permissive even when the claimed copied-pointer origin was absent. Inference: consumer admission could not enforce the producer's stronger object-origin condition. Positive dereferences demonstrated the fixture's tested values, not a general origin or lifetime rule. [Whole aggregate-pointer record](https://github.com/eunomia-bpf/ebpfos/blob/425b82456be4c334b45045bae93c21fdfa394509/tests/aggregate-pointer-identity/README.md).

## Options and trade-offs

Arena compatibility reduces initial porting effort but changes proof strength and may silently change faults. Hand-written safe components simplify proof while failing automatic Linux compilation. Typed in-place lowerings preserve object semantics and fit P3/P4, at higher compiler/provenance effort. Arena availability is not a measured runtime performance advantage or permission to weaken stock checking.

Forcing N_retag to be labelled rejected would falsify the measured stock behavior. Recording acceptance exposes the producer obligation. A copied-word recognizer can restrict an old compiler's casts at additional analysis effort, but a sidecar rule alone is not a stock proof of a live Linux object; blindly casting arbitrary scalars erases that distinction. Today's typed in-place entry/callee facts must preserve actual source origin, bounds and lifetime without reviving the arena tier. This costs compiler and closure work; no performance or general pointer-safety gain follows from the small mutation-tested fixture. [Historical producer contract and its explicit limit](https://github.com/eunomia-bpf/ebpfos/blob/425b82456be4c334b45045bae93c21fdfa394509/tests/aggregate-pointer-identity/README.md).

The failed local re-encoding offered less implementation work but did not carry a consistent stored-pointer representation. A complete offset/cast conversion would require rewriting every relevant producer/consumer and stored layout, at greater compiler and bootstrap effort; the September 8 controls establish only its narrow mechanism. Inference from the [reported reversion](https://github.com/eunomia-bpf/ebpfos/blob/7cbe943c87d07d9901335b8f00e8ea09814a74e4/docs/implementation.md): restored code identity prevents crediting that reverted attempt as progress, but does not prove the preceding image correct. Today's typed in-place compilation avoids reviving that compatibility route and still needs real object bounds, field authority and lifetime. [Design Verification and Not part of the design](../design.md). No performance comparison or complete pointer migration is claimed.

## Decision and rule location

[Design P3/P4 and Not part of the design](../design.md) excludes arena compatibility tiers; [AGENTS.md](../../AGENTS.md) prohibits type-erasing repairs that hide verifier structure.

## Notice it early

For an admitted access, state whether the verifier proved object bounds or only an address-space condition. Compare missing-page and stale-pointer behavior with native Linux.

Include a cast whose input lacks the claimed source origin, and report the actual verdict. Mutate each pointer word independently so a correct result cannot hide an unused dereference. Keep producer analysis, consumer admission and tested runtime values separate. [Recorded aggregate controls](https://github.com/eunomia-bpf/ebpfos/blob/425b82456be4c334b45045bae93c21fdfa394509/tests/aggregate-pointer-identity/README.md).

## Related lessons

[loaded pointer is scalar](loaded-pointer-is-scalar.md), [fault semantics](fault-semantics.md), [arena free representation](arena-free-representation.md).
