# Equivalent native BTF record trial, 2026-10-05

The generic C++ native-record alias candidate admits **9/73**, unchanged from
the recorded control. It is reverted: moving the first rejection without
adding an admission is no progress. The retained full pinned cut remains
**784 compiled / 9 accepted**, recorded in `3c6aaa1a`; it was not reloaded
in this trial. Composed execution is unmeasured; V composed gain is zero.

## Remaining type-loss cluster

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

## Measurement and rejection

All 73 captured input hashes match the previous run. The rebuilt control's
73 objects are byte-identical to its recorded `3c6aaa1a` objects. The candidate
changes 25 BTF sections and no executable section. Its 73 objects are loaded
in two real KVM guests on the same original matching image.

| Arm | Compiled | Accepted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Recorded control | 73 | 9 | 24 | 17 | 23 |
| Reverted candidate, fresh KVM loads | 73 | 9 | 4 | 17 | 43 |

There are no gained or lost admissions. All twenty changed failures now
report an ambiguous native record, for example
`arg#0 reference type('STRUCT inode') is ambiguous`. The unchanged stock
checker rejects these duplicate names during global-function BTF declaration
processing, even with equivalent native graphs. The candidate therefore
does not solve the boundary and is removed along with its new test helper.
The retained plugin is rebuilt from the unchanged `3c6aaa1a` source.

The four remaining class (a) rows are the interval-tree, vmap and scheduler
augmentation rotations. They receive `rb_node *` and access beyond that
record (offsets 24, 40 or 32, size eight). A container-of type description
alone supplies no enclosing-allocation proof at this entry. None is admitted
by the trial. The complete before/after messages are in the
[73-row table](btf-native-aliases-20261005.tsv).

Eight host pipeline tests pass, including emitted-BTF tests for equivalent
aliases and offset, qualifier, annotation, bitfield and flavor conflicts.
The test-only C++ helper additionally checks callback parameter name/type
distinctions. These candidate fixtures are preserved in the raw archive.
The read-only **73-object / 218-function** audit finds zero indirect callx
forms, reserved R11 operands or invalid terminal forms. The previous 30
invalid-form repairs remain at LLVM IR origins; this trial adds none.
All 73 case begins, load results and case ends, both guest ends, and positive
program FDs for all nine admissions are checked.

## Identities and raw evidence

Compiler: LLVM 18.1.3, frozen R C++ recipe `46662a6d`, safe Python build/load
orchestration from that checkpoint, and retained BTF pass `3c6aaa1a` versus
the archived candidate. Later changes in the shared checkout are excluded.
Inputs: `/workspaces/canonical/20261004-f696333e3/`, the original 1,031-root
cohort. Stock Linux 7.1.8 image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
Linked IR SHA-256:
`c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`.
Static loader libbpf SHA-256:
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
Loads use ordinary FENTRY diagnostics, flags zero, with no attach or L1
component flag. Verifier admission demonstrates no composed execution.

Raw: `results/v-btf-linkage-20261005.tar.xz`, containing both rebuilt object
arms, candidate C++/test snapshots, frozen recipe/plugins, hash comparisons,
73 load outcomes and the two new guest wire logs. Old decoded logs under
`recorded/` are control evidence from the preceding run, not new guests.
Unchanged source units are hash-matched to the captured input manifest and
reuse `results/v-btf-parameter-20261005.tar.xz`; redundant expanded inputs
and build intermediates are deleted. Archive integrity and artifact hashes
are checked before deleting the expanded evidence directory.

**End counts: fresh reverted trial 73 compiled / 9 accepted, (a)/(b)/(c)
4/17/43. Retained full canonical cut 784 compiled / 9 accepted, classes
24/17/734 (711 libbpf BTF-resolution failures in (c)); not reloaded here.
V composed gain 0.**
