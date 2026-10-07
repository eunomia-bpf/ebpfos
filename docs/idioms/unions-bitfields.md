# Unions and bitfields

## Verifier-native form

Recover source-selected alternatives through exact BTF/LLVM storage paths
and live type versions. A struct embedded through a union can have an
enclosing read view; stock readonly casts accept struct/void IDs, not union
IDs. The untrusted view supplies no allocation, lifetime or write authority.

A storage layout does not select an active alternative. Pointer propagation
requires the discriminator, full pointer width, qualifiers and lifetime on
every path. Overlapping pointer/integer members cannot become guessed
pointers. Integer union reads preserve their storage-width bit patterns and
establish no pointer provenance. General scalar-union recovery is unproven.

Bitfields retain source storage-unit loads, endian offsets, masks, shifts,
signedness and extensions. BTF and LLVM bitfield layouts must agree.
Preserve volatile widths and tearing; do not split atomic/packed loads.
Writes need equivalent read-modify-write, field ownership and synchronization.

## Compiler and runtime responsibilities

C++ passes preserve alternative selection and distinguish raw bits from
pointer facts. libbpf's C API provides exact BTF offsets and widths. Owners
construct objects and implement transitions/updates through compiled
exports. The compiled runtime supplies typed linking and version migration;
machine instructions without BPF forms use single-opcode KOperations.
No special union-access service or verifier rule is proposed.

## Soundness and limits

Views preserve addresses and source storage bytes. Extraction preserves
width, offset and signedness. Transitions and updates preserve ordering,
lifetime and atomicity. Layout compatibility cannot validate an inactive
pointer alternative.

Padding/spanning accesses, packed/unaligned fields, partial pointers,
missing discriminants, atomics, alternative lifetimes and stores remain
obligations. A bitfield reader does not prove union pointer recovery;
clearing one verifier error does not prove a closure.

## Closure pilots

`tracefs_d_revalidate` is a real bitfield-read candidate needing its full
closure and valid eventfs fixture. Select a second small real bitfield
reader. `can_vma_merge_left`/`can_vma_merge_right` are the integer-union
pilots reported below, with actual fields and complete helper closures.
Containing a union/bitfield that a function never reads does not count.

`free_tail_page_prepare` remains a larger union/container candidate with
additional effects. Compare bytes, identities and state with the separate
native oracle. It has no paired closure proof yet.
[Status](../../experiments/v-verifier/STATUS.md).

The [integer-union closure test](../../experiments/v-verifier/TYPE-CLOSURE-UNIONS.md)
now compiles both `can_vma_merge_left` and `can_vma_merge_right`, including
their shared `is_mergeable_anon_vma` callee: **2 admitted / 2 running,
2,048 paired cases / zero differences** in four-vCPU KVM. The fixture
writes the integer alternative and the original bodies read its flag-struct
view, preserving all storage bits. It supplies private live objects through
direct calls; it requires no additional type rule. This proves the tested
integer-storage subset. Pointer-union provenance and bitfields remain
unproven by paired closure tests. The
[container callback pilot](../../experiments/v-verifier/TYPE-CLOSURE-CONTAINERS.md)
also preserves `vmap_area`'s active integer aggregate union through reads
and writes, with full-width state comparison; it does not decode its pointer
alternative.
