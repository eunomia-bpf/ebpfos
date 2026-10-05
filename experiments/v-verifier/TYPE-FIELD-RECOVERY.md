# BTF field recovery trial, 2026-10-05

The generic constant-field recovery candidate adds **zero admissions** and is
not integrated into the compiler. Type propagation remains unresolved. A
fresh full KVM reload of M2's current frozen selection reproduces **892
compiled / 222 admitted**, with **(a)/(b)/(c) = 101/57/512** and zero changed
per-root verdicts. The [670-row decision table](cut-decision-table-pinned892-222-20261005.tsv)
records the current first failures. The source audit separates those 222
admissions into **115 source-bearing entries and 107 probes**; source presence
after diagnostic argument specialization does not prove the complete native
argument contract. No V source-bearing or composed gain was measured.

## Controlled type experiment

The largest initial cluster is 79 scalar dereferences. The trial also covers
all other current (a) roots, for 101 selected functions. It uses the exact
pinned `20261004-f696333e3` linked IR, image and BTF; frozen libbpf `cc0b1e61`;
cached F/P/U, section, import and inlining plugins from `655944a7`; and the
ABI/static-stack fixes from `40e7c774`. The driver and compiler sources are
captured with the raw results. Both variants use the same native cuts,
provider inputs, callback discovery, typed fentry entry and compiler passes.

The experimental LLVM pass follows source debug pointer types and BTF
member types through pointer loads and width-preserving casts. It recovers
constant byte GEPs at BTF field boundaries as struct GEPs, retaining their
addresses, inbounds property and source locations. Names and sizes resolve
against the matching BTF; ambiguous names and field starts are skipped.
When opaque-pointer optimization has removed the original LLVM struct, the
candidate can reconstruct its byte layout from BTF. This is source field
recovery, not a declaration of pointer trust, lifetime or writable ownership.

The candidate recovers **32 accesses in nine roots**, all in the scalar
cluster. Every executable section in all 100 compiled objects is
**byte-identical** to its control. Both variants were loaded in completed
four-vCPU KVM guests, and neither admitted a program:

| Trial | Compiled | Admitted | Next (a) | Next (b) | Next (c) | Codegen failures |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Typed control, all 101 (a) roots | 100 | 0 | 21 | 37 | 42 | 1 |
| BTF field recovery candidate | 100 | 0 | 21 | 37 | 42 | 1 |
| Candidate, scalar cluster only | 78 | 0 | 14 | 32 | 32 | 1 |

The [per-root comparison](type-field-recovery-20261005.tsv) includes recovery
counts and both actual terminal messages. A host native differential fixture
checks two recovered fields over 100,000 inputs; this is compiler diagnostics,
not a composed KVM execution claim. Neither spelling of the field address
changes the verifier's register provenance. No recovered-field candidate
replaces a selected object, and the unsuccessful pass is retained only in the
untracked experiment archive.

The 21 remaining typed (a) decisions comprise ten scalar accesses, eight
container/variable-offset accesses, two per-CPU provenance failures and one
map-pointer arithmetic failure. Of the later barriers, 27 reject readonly
accesses, 27 deny native imports, eight deny KOperations, six lack the typed
entry's BTF FUNC, six reject pointer/integer operations, four reject bounds
or loops, and one lacks extern BTF. Compiler field spelling cannot supply the
missing live object, enclosing allocation or write authority.

## Census and diagnostics

The original 891/221 selected census has 101/56/513 first failures. M2's newer
892/222 accumulation adds compiled `kernel_fpu_end`, which reaches a readonly
write rejection (b), and admits the map-only `mm_free_global_asid` probe,
removing its denied-import row (c). That is **M2 movement**, not a V type gain.
All other selected decisions retain their class in this full reload.

The terminal parser now retains `failed to find kernel BTF type ID` before
the later generic object-load cleanup message. Six typed trials stopped
before verification because their exact attachment names are absent from the
image's BTF. They remain class (c), explicitly `missing_entry_btf`. Three
regressions pass. This diagnostic change was committed as `3faf4674`; the
upstream checker is unchanged.

The first three full-load batches completed with the original harness. While
the run was active, another lane changed the shared loader to call an API
absent from the frozen libbpf. Six subsequent attempts therefore failed to
link before boot. Their raw failures are retained under
`full-load/preboot-failures/`; they are not verifier rejections. Re-running
those six batches with the original `3faf4674` harness/loader source snapshot
completed all 892 cases, preserving the same image and frozen library.
Every completed guest prints `F_GUEST_END`; the existing exit helper then
fails `ioperm` and panics, so the nonzero harness status is retained.

The preceding origin fixes still produce valid instruction forms in all 30
focused retries. The frozen selection continues to expose 88 emitted-form
first failures; this run does not claim those selected objects were rebuilt
or repaired. No limits, checker semantics or kernel source were changed by V.
Arena scratch provides isolation, not verification of kernel-object access.

Raw sources, controlled objects, field recovery logs, native test output,
three focused guest loads and nine completed census batches are archived in
`results/v-type-flow-20261005.tar.gz`. Disposable guest filesystem copies are
removed; the census reuses the frozen objects in
`/workspaces/canonical/20261004-f696333e3/selected892-boot-audited/`.
The preceding V archive was also compacted by removing duplicate guest
filesystems/initramfs and frozen census object copies, retaining compiler
trial objects, source snapshots, guest logs and verdicts.

**End of run: 892 compiled / 222 diagnostic admissions; (a)/(b)/(c)
101/57/512. V type-admission gain 0; V composed gain 0.**
