# Enclosing BTF views through identical address aliases, 2026-10-06

C++ LLVM/libbpf change `0332f676` preserves an enclosing-record view across
address-identical PHIs and selects. Paired stock KVM loads remain **790 built /
22 accepted**. Candidate classes (a)/(b)/(c) are **61/45/662**, versus control
**62/45/661**. One additional read clears one first container error;
**zero additional functions pass load or run composed**.

## Observed compiler bug and generic rule

In the retained `insert_vmap_area` cut, a source container view places
`vmap_area` at offset −16 from the native loop `rb_node` pointer `%13`.
The later read at offset 32 uses `%.lcssa`, a single-input loop-exit PHI
of that same pointer. The preceding consumer treats the PHI as a new root,
so it cannot match the existing enclosing view. LLVM API inspection records
that distinction and the candidate's canonical root `%13`. The enclosing
read's native record offset is 48.

The read consumer now follows a PHI or select only when every incoming
address resolves to the **same LLVM SSA root and constant offset**. Equal
native pointee types alone are insufficient. Nested identity aliases and
equal-offset address expressions work; different roots or offsets, nullable
alternatives, unknown offsets, narrowing and cycles remain unresolved.
An unresolved join retains its own root, preserving the preceding behavior.
Constant-offset arithmetic retains its overflow checks.

The joins are retained in IR. Source guards, comparisons, stores, atomic
operations and volatile semantics are preserved. The existing source view,
native member relationship and native field checks still establish the
read type. The rule grants no pointer trust, ownership or write authority.
The experimental read consumer remains opt-in; the default recipe is
unchanged. No kernel code, verifier semantics or limits, bytecode rewriting,
source/IR text matching or deleted Python generator is involved. The
upstream classifier is byte-identical to the preceding run.

## Paired measurement

Both arms freshly compile **56 targets: 32 container / 24 scalar** using the
same `71aa4d5e` type-recovery plugin and the protected compiler and runtime.
Only the enclosing-read consumer differs. All 56 control objects exactly
match the preceding [recorded objects](BTF-MEMBER-POINTER-FACTS.md).
The completed protected cut has **1,006 roots**; **950 build outcomes / 734
emitted objects** are reused. All 790 restored object hashes and all 65
retained source-input hashes match the preceding census. Both arms freshly
load all 790 objects. This is a targeted rebuild, not a fresh whole-cohort
build or IR extraction.

| Measurement | Control | Candidate |
| --- | ---: | ---: |
| Built / accepted | 790 / 22 | 790 / 22 |
| First classes (a)/(b)/(c) | 62/45/661 | 61/45/662 |
| Container / scalar first failures | 32 / 24 | 31 / 24 |
| Container reads / fresh roots with reads | 15 / 8 | 16 / 8 |
| Container views in fresh targets | 22 | 22 |
| Native pointer reads in fresh targets | 125 | 125 |
| Target functions accepted | 0 / 56 | 0 / 56 |

Only `insert_vmap_area` changes object bytes, executable sections and its
first diagnostic: `access beyond struct rb_node at off 32 size 8` becomes
`65: (7b) *(u64 *)(r6 +16) = r1`. The candidate verifier log ends at that
store; the unchanged classifier records class (c), without establishing a
more specific reason. No function moves past load. The
[complete table](btf-container-aliases-6531-20261006.tsv) retains every build
outcome, verdict, class, cluster and raw diagnostic.

Real composition binds the unchanged 22 admitted objects and exercises
**20 clean providers**, with **4,850 compiled calls / zero fallbacks**,
successful native-equal BusyBox output and no divergence. `kernfs_active`
and `tracefs_d_revalidate` remain unexercised. There is no composed coverage
gain.

Both full instruction-form audits cover **790 objects / 2,639 functions /
790 published exits / 50 KOperation sidecars**, with no indirect calls,
reserved-register operands or invalid terminals. The native fatal-bug
no-return BTF flag remains intact. The previously committed fixes for the
original 30 invalid forms remain at their LLVM IR origins.

The new LLVM API fixture tests 11 alias cases, recovering four valid reads
versus zero in the control. It checks address equality, original guards and
stores, atomic/volatile attributes, negative cases and idempotence. **2,000
native differential pairs**, with distinct enclosing objects and both select
branches, pass. Existing container, loop, finite-field and void-alias
regressions also pass. Host checks are diagnostics; execution claims above
come from KVM.

LLVM **18.1.3**, Linux **7.1.8**, protected matching runtime
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`; image SHA-256
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
All three guests hold the shared KVM lock, use four vCPUs / 2 GiB, reach
`F_GUEST_END`, exit zero and require no console recovery. Four compile
workers maximum; no kernel build or LTO link occurs.

## Raw evidence and disk

`results/v-container-aliases-6531-20261006.tar.gz` retains effective recipes,
112 freshly emitted objects, compiler artifacts/sources, before/after LLVM
origin inspection, host checks, three guest transcripts, form audits and
the complete census. Earlier V archives supply reused objects and source
cuts; this archive hashes the retained 65 inputs without duplicating IR.
Before building, no obsolete owned build variant or expanded completed result
remained. Archive: **5,163 files / 33,423,502 bytes**; SHA-256:
`b6f8c24953f2e95277a77304944c50f4f381428bab12fff921994cc9a553fdcc`.
Every archived content hash is verified after packing; `gzip -t` passes.
Completed owned variants and expanded results are removed; one active build
root remains.

**End counts: 22 accepted; classes 61/45/662; 20 clean composed;
new admissions 0.**
