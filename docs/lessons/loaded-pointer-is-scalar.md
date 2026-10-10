# Memory bytes did not retain pointer provenance

Typed source storage and address bits are not automatically a verifier pointer capability. A pointer-chain read can fail even when the first object’s bounds are known.

## What happened

An earlier compiler repair appears on 2026-08-29 in [69ba8a47](https://github.com/eunomia-bpf/ebpfos/commit/69ba8a47a6053184f195f16bacb2640f1112dab9). The C++ pass replaced an inline MOV marker carrying nonzero offset/immediate fields with two real `bpf_rdonly_cast` calls and pinned-image BTF IDs. It moved the embedded-node displacement before the cast and made the PHI carry the enclosing object base, rebuilding the next-field address from that base. Relation selection changed from a supplied function/offset to one discovered loaded-pointer/PHI/backedge shape; the implementation still identified an allocator cache through a matching global name. This patch and its committed host fixtures describe a narrow compiler transformation, not a new recorded KVM admission or general authority proof. Inference: replacing the encoding and finding a BTF type cannot by itself prove allocator membership, pointee lifetime or write permission. The source null comparison still uses the raw progress load; this patch is not evidence of the separate later [all-uses null-check defect](readonly-cast-source-nullness.md).

The original index records `PTR_TO_MEM` loaded pointers rejecting `invalid mem access scalar`. The [successor retrospective](../history/successor-retrospective.md) dates the analogous `task->cred` scalar failure to the August–September route (instruction 108613, commit `79ee946` in the [phase record](../history/2026-06-to-09-phases.md)). The [BTF pointer-read archive](../history/toolchain-before-end-state/v-native-read-trials/BTF-POINTER-READS.md) and [2026-10-09 per-CPU controls](../idioms/per-cpu-pointers.md) show later forms of the gap.

The [September 8 runtime-root control](https://github.com/eunomia-bpf/ebpfos/blob/abf2e8bf/results/runtime-object-roots-20260908/review.md) accepted the earlier offset-56 read using a 4,096-byte map root, then rejected a write through the loaded preemption-count pointer after 423 processed instructions. The native binder could not publish object-specific roots and was changed to reject them instead of resolving them to the whole arena. Boundaries for one containing object did not grant authority to its stored pointee. The [closed-source-storage rule](https://github.com/eunomia-bpf/ebpfos/blob/a04d0378/results/source-pointer-storage-execution-20260908-v1/scope.md) retained a live load and required a dominating source store; its 21 host tests passed, but it transformed zero loads in the actual BusyBox closure and left full v75 code/state/constant bytes equal to v72b. The retained full compiler failure remained a scalar reload/dereference at 108463/108464 after 412 processed instructions. No redundant KVM rerun or complete pointer/lifetime solution was claimed.

## Root cause

The stock abstract state tracks capabilities, not arbitrary words that happen to contain addresses. Inference: metadata recovery was sometimes being asked to establish missing runtime pointer authority.

## Options and trade-offs

Restoring BTF metadata repairs lost source descriptions but cannot authorize a scalar dereference. Arena casting makes address arithmetic easier while losing per-object proof. Proven closed private stores can preserve an existing capability through SSA, but do not solve shared pointer publication generally. A typed-object producer/chain contract costs design and stock-control work and fits P3/P4; no native fallback or invented trusted pointer is permitted.

The [August 29 approach](https://github.com/eunomia-bpf/ebpfos/commit/69ba8a47a6053184f195f16bacb2640f1112dab9) traded a custom instruction marker for an explicit stock kfunc interface and required enclosing-object address reconstruction. That adds compiler/BTF work and two emitted calls per recognized chain step, with no measured runtime cost in this patch. Keeping address arithmetic and source observations faithful is necessary even when a cast supplies a read description; granting writable or live-object authority from a cache-name match would exceed its evidence. Today the complete source allocation/publication protocol must establish those obligations rather than make this old pattern a blanket pointer conversion. [Design memory and verification](../design.md).

## Decision and rule location

[Design Verification](../design.md) and the [memory-model task](../implementation.md) require actual typed pointers, lifetime and source field authority. [Idiom README](../idioms/README.md) records closed-rule scopes.

## Notice it early

Inspect register kinds after every pointer load, not only the incoming BTF signature. Distinguish missing metadata from missing provenance.

## Related lessons

[typed memory model](typed-memory-model.md), [debug type recovery](debug-type-recovery.md), [arena confinement](arena-confinement.md).
