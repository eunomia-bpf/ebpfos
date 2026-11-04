# Equivalent native BTF record trial, 2026-10-05

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The generic C++ native-record alias candidate admits **9/73**, unchanged from
the recorded control. It is reverted: moving the first rejection without
adding an admission is no progress. The retained full pinned cut remains
**784 compiled / 9 accepted**, recorded in `3c6aaa1a`; it was not reloaded
in this trial. Composed execution is unmeasured; V composed gain is zero.

Twenty of the retained 24 class (a) failures occur at the generated global
native-ABI export, before checking its original source callee. Their native
parameter records have duplicate complete names. Examples in the pinned BTF
are `task_struct` (45843/45844), `inode` (36989/36990), `kernfs_node`
(38169/38170), `file` (34877/34878), `dentry` (33095/33096),
`dentry_operations` (33108/33109) and `mm_struct` (39443/39444).
Read-only graph inspection finds equivalent C type graphs for these pairs.
This establishes neither why the native producer retained duplicates nor
that the stock checker accepts them as one reference type.

The trial replaces the native-name uniqueness guard, for call contracts
only, with a recursive equivalence check over every same-name native record.
It compares sizes, kinds, field names and offsets, bitfields, qualifiers,
arrays, enum values, callback parameter types and declaration/type tags.
Declaration-tag component indices and multiplicities are preserved. Callback
parameter spellings are excluded from C signature equality. Cycles are
compared recursively; conflicting layouts, qualifiers or annotations still
exclude recovery. Existing source/native graph and actual LLVM ABI checks
remain, and standalone source-value matching stays strict.

Source prototypes, function linkage and executable IR are preserved. The
trial only recovers the existing stock `arg:untrusted` pointer contract.
It changes no kernel source, native BTF, upstream checker or verifier limit.
It uses LLVM C++ and libbpf's C API, with no product Python generator or ELF
post-processing. No removed generator was restored or invoked.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-btf-linkage-20261005.tar.xz](../../results/v-btf-linkage-20261005.tar.xz), [results/v-btf-parameter-20261005.tar.xz](../../results/v-btf-parameter-20261005.tar.xz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-native-aliases).
