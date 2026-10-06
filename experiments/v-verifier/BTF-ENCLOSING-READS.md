# Enclosing-record read recovery, 2026-10-06

The experimental C++ LLVM pass `4273e859` recovers 38 enclosing-record
read addresses in 14 residual container roots. Fresh stock KVM still accepts
**22/790 built functions**: **zero new roots move past load**. First-failure
classes (a)/(b)/(c) change **135/43/590 → 126/43/599**. Ten first container
errors clear, revealing other failures. This is diagnostic progress with
**zero admission or composed gain**; the default compiler recipe is unchanged.

## Rule and scope

`ebpfos-btf-container-reads` consumes source LLVM debug types and the matching
image's BTF through libbpf. It matches complete enclosing records while
allowing nested source forward declarations, retains qualifiers and type
tags, and rejects ambiguous native parents. Duplicate child BTF IDs require
equal full native storage graphs. A local source pointer view must refer to
a real embedded, by-value struct at the recovered constant displacement.
Pointer fields, unions and arrays do not establish an enclosing relationship.

LLVM optimization sometimes represents the view only as a debug expression.
The pass uses LLVM's expression and address APIs, including full-width
pointer/integer conversions. It excludes narrowing, variable displacement,
fragments and dereferencing expressions. The actual `mount` and
`anon_vma_chain` conversions both recover a **−32** parent-base displacement.
The previous linkage report's zero-offset mount description is corrected.

For an eligible scalar or pointer load of at most eight bytes, the pass
calls the existing stock `bpf_rdonly_cast` on the enclosing base and uses
the recovered field address only for that load. The original byte address
is preserved. Existing valid child reads, raw comparisons, returned and
stored values, stores and atomics are left intact. Conflicting enclosing
views are skipped. There is no new trusted, writable or per-CPU authority,
kernel change, checker change, budget change or post-codegen rewriting.
The checker still rejects resulting untrusted pointer uses where required.

## Matching-image measurement

This round uses the completed **1,006-root 6531 cohort** and compiler recipe
`db39f5fc` plus linkage correction `8de8e4de`. Durable runtime:
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`.
Linux **7.1.8**, LLVM **18.1.3**; image SHA-256
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
The coordinator's earlier 110 container / 67 scalar snapshot differs from
this completed cohort: after the previous linkage correction it has
47 container / 83 scalar first failures.

All **47 residual container roots are freshly compiled**, all succeed,
and all **790 emitted objects are freshly loaded in KVM**. The other 959
build outcomes are explicitly reused, including 743 exact recorded objects.
This is not a fresh full-cohort compilation or a fresh paired control guest.
The candidate appends only the experimental enclosing-read pass after the
protected recipe's pre-entry type recovery; the existing type plugin is
unchanged. Four compiler workers are used. Both guests hold the shared KVM
lock, use four vCPUs and 2 GiB, complete `F_GUEST_END`, exit zero, and need
no console recovery. No kernel build or LTO link is performed.

Fourteen candidate objects change executable sections. The other 33 remain
identical there. Exactly ten load diagnostics change, all in the target set;
all admitted objects remain unchanged. The 47 targets admit **0**, with
classes **38/0/9**. Ten clear the first container error: five reach native
kfunc permissions, two expose untrusted-to-per-CPU pointer arguments, two
end on store instructions and one reaches a scalar dereference. These raw
terminal diagnostics are retained; the unchanged decision-table taxonomy
classifies per-CPU trust failures and printed stores as class (c).
The remaining first failures include **37 container and 84 scalar** rows.

Composition loads and binds **22**, exercises/runs **20**, and performs
**1,977 compiled calls / zero fallbacks**. BusyBox succeeds with output equal
to native. `kernfs_active` and `tracefs_d_revalidate` receive no calls in this
run. The previous run exercised 21; these are observed workload counts, not
a compiler admission regression. Every composed provider uses an unchanged
control object. No generated enclosing-read instruction runs in this guest.

## Validation and evidence

Host tests cover five positive reads (negative offset, first member, guarded,
integer-carried and volatile), one conflicting view, invalid helper ABI and
tags, wrong/ambiguous parent layouts, scalar origin, narrowing, variable/wrong
offsets, unchanged stores/atomics/raw comparisons, exact load addresses,
idempotence and **2,000 native differential inputs**, including the original
null guard. Existing type/ABI tests pass. These are host diagnostics, not
KVM execution evidence for candidate functions.

```
python3 tools/componentizer/test_btf_container.py \
  --plugin .build/v-container-6531/container-reads.so \
  --types .build/v-container-6531/btf-types.so
python3 tools/componentizer/test_btf_types.py \
  --plugin .build/v-container-6531/btf-types.so \
  --abi-plugin .build/v-container-6531/compiler/abi.so
```

Read-only audits cover **790 objects / 2,639 functions / 790 published
exits / 50 KOperation sidecars**, with zero indirect-call forms, reserved
register operands or invalid terminals. The legitimate fatal terminal's
native FUNC ID 33152 has actual sorted registration flags 131072
(`KF_NORETURN`). The original 30 form fixes remain at their LLVM origins;
see [the ABI/form report](ABI-TYPE-PROPAGATION.md).

Raw: `results/v-enclosing-6531-20261006.tar.gz`, with new objects, compiler
snapshots, recipes, host tests, comparisons, raw wire and decoded KVM logs,
entry reports, sorted native flags and form audits. Reused exact objects are
reconstructed from `results/v-container-6531-20261006.tar.gz` (original object
archive overlaid with its 120 candidates), then these 47 candidates.
Four focused diagnostic IR files are retained: source and rewritten
`probe/11845-8.bc`, `probe/13687-8.bc`, `probe/11845-container.bc`, and
`probe/13687-container.bc`. Large linked IR and kernel images stay canonical.
No removed Python generator is restored or called; retained Python only
orchestrates, tests or reads evidence. Completed owned outputs are archived
and removed after archive content/hash verification. The
[complete 1,006-row table](btf-enclosing-6531-20261006.tsv) distinguishes
fresh and reused outcomes.

Archive: **16,056,211 bytes / 2,864 content-checked files**, SHA-256
`c366e58feba76381392af98d79a41ec38c4190db0323b4e895efcbb3cf963179`.

**End counts: 22 accepted / 790 built; classes 126/43/599;
20 clean composed; V admission/composed gain 0.**
