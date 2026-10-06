# Unions and bitfields

## Verifier-native form

An enclosing struct can embed a native record through a union. Follow the
exact native storage path and constant member offset, validate the complete
storage graph and emit an untrusted struct read view. The existing
[C++ container pass](../../tools/componentizer/btf_container_pass.cpp)
supports this subset. The stock readonly cast takes a **struct or void** ID;
a union ID is not itself an accepted cast target.

A union's storage layout does not identify its active alternative. Pointer
propagation must require a proven source-selected alternative and its full
pointer width, qualifiers and lifetime; overlapping integer/pointer members
must not collapse into a guessed pointer type. For integer reads, preserve
the source storage-unit load and bit pattern even if the union also contains
a pointer, and let the stock verifier check the native enclosing field.
A whole-width scalar-storage predicate separated from pointer inference is
a possible compiler design, not an implemented or verified rollout here.
The unverified draft of that predicate was reverted at the phase switch.

For bitfields, LLVM emits the original storage-unit load, shift/mask and
signed or unsigned extension using exact target endian/layout information.
BTF member bit offset/width and LLVM DI bitfield layout must agree. Preserve
volatile accesses and source access width; do not split an atomic or packed
storage unit into independent reads. Bitfield writes require a matching
read-modify-write operation and field ownership, not a relaxed read rule.

## Compiler and L1

LLVM chooses only source-proven views, retains discriminant control flow
and lowered storage operations, and keeps pointer facts separate from raw
union bits. It must carry these facts before optimizations erase the source
alternative. libbpf provides exact native BTF, including bitfield offsets.
L1 supplies ordinary typed entries, epochs and any actual atomic effect
service selected by generic MC/KOperation lowering. No union-specific kernel
access hook or verifier change is required for reads that stock BTF permits.
U's authority/effect designs are required for stores and references.

## Soundness and limits

An enclosing view changes no numerical address and must agree with the
native allocation and layout. Union reinterpretation must preserve the
source bytes rather than assume inactive storage is a different allocation.
Bit extraction uses the same storage width, endian offset, signedness and
mask. Load/store ordering, tearing and concurrent updates must match the
source operation.

Padding/spanning accesses, partial pointer reads, ambiguous pointer
alternatives, packed/unaligned accesses, atomics, inactive-member lifetime,
unknown discriminator, write authority and native imported-call permission
remain limits. A bitfield-backed flag read is not proof of arbitrary union
pointer recovery. The preceding 6531 union-embedding run cleared a page/folio
read error but admitted **zero** additional functions; advancing the first
error is not a successful idiom pilot.

## Real pilots

`free_vmap_area_rb_augment_cb_rotate` combines a container view and scalar/
pointer union overlap; `free_tail_page_prepare` combines page/folio union
storage, writes and native calls; `tracefs_d_revalidate` reads the
`eventfs_inode::is_freed` bitfield. All are current-cohort targets. They must
be distinguished in reporting: a successful bitfield read alone does not
prove the two union/container cases. Results: [pilot status](README.md).

**Pilot result: 3 built / 1 admitted / 0 running.** The admitted bitfield
reader is unbound; the union/container cases retain enclosing-access failures.
No complete union/bitfield pilot has passed.

## First in-place bitfield reader

The same original `tracefs_d_revalidate` body is now freshly admitted and
bound on an isolated matching-source image. It receives **3,552** compiled
calls in the focused tracefs workload, with zero fallbacks and native-equal
output in four-vCPU KVM. The default BusyBox workload leaves it uncalled.
This is **one** successful bitfield reader, below the required two or three
real pilots. The two union/container cases remain unproven; there is no
union pointer, bitfield write or general rollout claim.
[Execution evidence](../../experiments/v-verifier/LIST-PREDICATE-PILOTS.md).
