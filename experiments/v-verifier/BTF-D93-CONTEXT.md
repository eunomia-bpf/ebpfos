# Preserve exact native argument identity, 2026-10-05

The generic C++ entry rule adds **five stock admissions**, with no losses,
on the frozen matching d93 cohort: **148 compiled / 12 accepted → 148/17**.
Four gains have field-reading source bodies; `inode_just_drop` is empty in
this configuration. No composed execution is demonstrated.

## Rule and image dependency

The stock global-call contract resolves native struct pointers by name.
The [alias trial](BTF-NATIVE-ALIASES.md) shows that duplicate complete native
record names remain ambiguous even when their graphs agree. The
[original context trial](BTF-NATIVE-CONTEXT.md) retained exact argument
identity but gained no admissions on an image lacking its L1 result services.

The d93 image has those services. The C++ entry emitter now selects the
existing checked native-context ABI when a native struct-pointer parameter
has multiple same-name records, including CO-RE flavors. The native FUNC and
parameter index retain the exact native type ID. The actual export becomes
the context root; LLVM inlines its forwarding wrapper, and reachable source
bodies are genuinely private and checked from their caller context. Their
source operations and types are retained. The type pass's graph checks and
native-name uniqueness guards remain unchanged.

There is no falsely static public export or unverified callable wrapper.
All sixty candidate context entries have only `ebpfos_program` as
BTF_FUNC_GLOBAL; retained source bodies are static. The final C++ entry
validator accepts their actual context contracts. Scalar and pointer result
channels are preserved; results are not discarded to pass a load. No kernel,
native BTF, checker, limit or bytecode changes. Python only orchestrates,
reports and tests; no removed generator was restored or invoked.

## Complete frozen d93 build and paired loads

The cohort is **1,028** functions from `/workspaces/canonical/20261005-d93da09c4/`.
Its manifest and all 184 available source units are captured before later
shared-checkout changes. The other 844 roots retain their recorded
unavailable-native-import extraction stops. Both arms rebuild all cohort
rows and load all 148 emitted objects in real four-vCPU KVM guests.

| Arm | Compiled | Accepted | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Current committed entry emitter control | 148 | 12 | 38 | 8 | 90 |
| Exact native-context candidate | 148 | **17** | **22** | **9** | **100** |

The accepted gains and original source body diagnostics are:

| Function | Source loads / stores | Named source GEP records |
| --- | ---: | --- |
| `choose_idle_cpu` | 7 / 0 | `rq`, `task_struct` |
| `d_op_flags` | 7 / 0 | `dentry_operations` |
| `inode_just_drop` | 0 / 0 | none; empty configured body |
| `kernfs_active` | 2 / 0 | `kernfs_node` |
| `tracefs_d_revalidate` | 2 / 0 | `dentry`, `eventfs_inode` |

The source diagnostic reads LLVM APIs, without source/IR text matching or
mutation. These are verified field-reading bodies, not claims that their
field accesses executed in this load-only guest. Complete compiler and load
outcomes are in the [1,028-row table](btf-d93-context-20261005.tsv).
The published table uses `-` for absent entry modes and LF line endings;
the original comparison table is retained in the raw archive.

Compared with M2's preceding 147-object build, the control additionally emits
`__zone_watermark_ok` through the already-committed wide-entry lowering; it
remains rejected. That compilation gain is not attributed to this rule.
The candidate retains exactly the control's emitted set. `current_time` and
`timestamp_truncate` stop at unsupported aggregate context results instead
of their previous backend failure. Stage counts are control **844 extract /
20 codegen / 15 entry / one lower**, candidate **844/18/17/1**.

This is an actual entry conversion: 59 objects change executable sections,
and 89 remain byte-identical. The emitted function count decreases by the
59 forwarding wrappers removed through LLVM inlining. Source bodies remain
visible to the stock checker. The native-context ABI also exposes legitimate
readonly, scalar-field and enclosing-allocation failures; their class moves
are not additional progress.

## Original pinned cut and validation

The original `/workspaces/canonical/20261004-f696333e3/` focused 73-root retry
is rebuilt and loaded with the final merged emitter. It remains **73 compiled /
9 accepted, (a)/(b)/(c) 7/20/37**. All 73 input hashes match their captured
sources, and every emitted object is byte-identical to the previous context
candidate. Its absent L1 services remain real failures. The last complete
original 1,031-root census is the earlier **784 compiled / 9 accepted,
classes 24/17/734**, including 711 libbpf BTF-resolution failures; that full
census is not rerun with this rule.

Eleven entry tests pass for both the isolated rule and the final emitter
merged with LK's separately committed private-storage metadata. The new
test-only C++ fixture adds equivalent and conflicting native record names
while preserving original FUNC/argument IDs. It checks context selection,
native pointer/value forwarding through `UINT64_MAX`, actual BPF emission,
entry validation and the unchanged unique-name export path. Nine d93 samples
(all gains and four pointer-return objects) replay byte-identically with the
merged emitter. Failed setup diagnostics are retained alongside the passing
complete runs.

Read-only form audits cover **529 control, 470 candidate and 192 original-cut
functions** across 369 objects: zero callx forms, reserved R11 operands or
invalid terminal forms. The previous thirty form fixes stay at LLVM origins.
All **369 stock loads**, four guest ends and **38 positive admission FDs**
are checked. No load is inferred from an interrupted guest.

## Identities and evidence

LLVM 18.1.3; frozen M2 C++ plugins and safe orchestration at `bf607796`,
committed entry emitter through `6e39f1eb` for the control and this rule for
the candidate. The same current entry validator is used in both arms.
The merged replay includes LK's private-storage metadata in `48b96e0a`.
M2 repinned to 5ed while this experiment ran; these d93 counts are not a
measurement of that newer cohort.

The unchanged stock checker in Linux 7.1.8 loads both d93 arms as FENTRY
components with the same existing flag `1 << 10`, no attach and no authority
table changes. Original-cut loads use their original flags zero.
d93 image SHA-256:
`05bf894843c1a534de0db38b7e73d3711915f64acc16cd408a678a0a74ce860a`.
Linked IR SHA-256:
`cca1f30af74059d53b4522ca734a1d852a3f34bbb88158ba57406975d8db3293`.
Static libbpf SHA-256:
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.

Raw: `results/v-btf-d93-context-20261005.tar.xz`, containing source units,
compiler snapshots/plugins, object arms, source/hash and byte comparisons,
all four guest wire logs and complete verdicts. Original source units reuse
`results/v-btf-parameter-20261005.tar.xz`; the exact original prior objects
reuse `results/v-btf-context-20261005.tar.xz`. Expanded evidence and owned
build intermediates are deleted after archive integrity/artifact checks.
The paired native-output control has zero bindings and demonstrates no
composed execution. V composed gain is zero.

**End counts: frozen d93 148 compiled / 17 accepted, (a)/(b)/(c) 22/9/100.
Fresh original focused cut 73/9, classes 7/20/37. Last complete original
cut 784/9, classes 24/17/734, not rerun here. V composed gain 0.**
