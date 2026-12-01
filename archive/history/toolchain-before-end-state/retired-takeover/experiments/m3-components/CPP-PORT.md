# C++ toolchain port (2026-10-05)

The product Python generators were removed by `bf36c005`. M3 replaces their
BTF analysis with `tools/ownership/btf_model.cpp`, using libbpf's BTF C API,
LLVM JSON and SHA-256. LLVM's existing E2 pass remains the source of IR facts;
report rendering stays in Python. No source/IR text matching is introduced.

## Verified first step

```sh
sh tools/ownership/build-btf-tools.sh .build/m3-cpp-port
.build/m3-cpp-port/btf-versions \
  --btf /workspaces/canonical/20261004-f696333e3/vmlinux.btf \
  --elf /workspaces/canonical/20261004-f696333e3/vmlinux \
  --out .build/m3-cpp-port/versions.json
.build/m3-cpp-port/field-ownership \
  --manifest archive/experiments/m3-components/manifest.json.gz \
  --btf /workspaces/canonical/20261004-f696333e3/vmlinux.btf \
  --elf /workspaces/canonical/20261004-f696333e3/vmlinux \
  --out results/m3-cpp-port-20261005/field-ownership.tsv \
  --summary results/m3-cpp-port-20261005/field-summary.json
python3 tools/ownership/test_btf_cpp.py .build/m3-cpp-port
```

All **3,520** BTF layout records under **3,357** named types equal the retained manifest;
no version changes. The model preserves the established bpftool enum encoding
so existing hashes remain stable, including unsigned ENUM values stored as
negative signed 32-bit numbers. The tool does not execute bpftool.

The C++ ownership table is **byte-identical** to the published table:
**9,708 rows**, **6,444 owner candidates**, **2,390 ambiguous**, **874 without
writers**. Ambiguous reasons: 1,862 shared writer sources, 291 ambiguous
source types, four overlapping members, 233 unresolved fields. No ambiguous
field selects an owner. Matching native ELF supplies pointer size; raw BTF
alone leaves pointer extent unknown. Fixed array matching retains exact
element boundaries, bounds and all overlapping matches.

Real Clang-generated BTF fixtures test added fields changing versions,
anonymous typedefs, bitfield widths, callable object versions, overlap,
source ambiguity, unknown/shared writers, absent fields and mismatched versions.
Raw output: `results/m3-cpp-port-20261005/`. Large version JSON stays in `.build/`.

At the first step, the full census was retained output from the retired
generator: **1,605** candidates; median two functions,
maximum 769; **1,001** assigned tables, 999 typed; **17,083** typed imports,
213 unresolved; **584/1,031** BusyBox functions assigned. All counts unchanged.
Ownership is candidate evidence, not a synchronization, lifetime or exclusivity
proof. The completed E2/P join and LLVM migration port are reported below.
The first static step claimed no new execution or unified running count.

## LLVM migration emission and KVM

`tools/componentizer/migrate/version_pass.cpp` runs an LLVM module pass that
emits `gm_migrate_generated` as IR. `llc` produces its native object; the
layout headers carry constants and a declaration only. libbpf supplies field
names, types, offsets and version hashes. The emitter rejects changed/removed,
bitfield, overlapping and unknown-sized members, checks destination bounds,
and copies unchanged fields after zeroing the new object. Version binding
checks the discovered old component against live BTF. Native memory tests cover
relocated fields, zero additions, range overlap, invalid sizes and rejection
of incompatible schemas. An observed dangling JSON string was fixed by owning
the manifest component ID before releasing the parsed manifest.

```sh
sh tools/componentizer/migrate/build-version-pass.sh .build/m3-cpp-port/version-pass
python3 tools/componentizer/migrate/test_version_pass.py .build/m3-cpp-port/version-pass
M3_PIPE_VERSION_RUN="$PWD/results/m3-cpp-migration-20261005/kvm" \
  sh archive/experiments/m3-components/run-pipe-version-kvm.sh
```

The four-vCPU KVM trial adds `component_epoch` to `pipe_buffer` (40 → 48
bytes), copies six fields and zeroes the addition through G's existing relayout
path. All **16** live buffer entries migrate; the unchanged caller observes
old/new/rollback epochs **1/2/3**. Normal rollback and a failure injected after
**8** migrated entries restore **14** native bytes. Guest and workload statuses
are zero; QEMU's debug-exit success encoding is 1. Stock guest Linux is
`7.1.8-00274-g94ef8c32f3d5-dirty`, Clang BPF 18.1.3, native GCC 13.3.0.
Raw guest output and versions: `results/m3-cpp-migration-20261005/kvm/`;
native test output: `results/m3-cpp-port-20261005/migration-tests.log`.

The arena accessors are ordinary static diagnostic fixture C parameterized by
BTF layout data; no source slicing or Python code generation remains. Original
pipe methods remain native. Arena isolation does not verify the migrated graph;
external references, synchronization and lifetime remain unresolved. This port
moves migration production to C++/LLVM and adds **zero** composed BusyBox
functions. Whole discovery counts remain **1,605** candidates and **584/1,031**
BusyBox assignments while the C++ E2/P join is being checked.


## Whole linked-IR discovery in C++

`tools/componentizer/discovery/discover.cpp` joins E2 ownership and P inventory
facts from LLVM passes with libbpf BTF. Registrations resolve through BTF member
and pointer graphs; callable matching uses canonical BTF signatures. No regular
expressions or source/IR text parsing are used. The join retains shared source
types, tied table placements, missing BTF interfaces and overlapping fields as
explicit ambiguity. Python is limited to reports and tests.

Fresh E2 and P passes ran on the pinned canonical linked IR, overwriting their
reusable `.build/m3-discovery-inputs/{ownership,ops-callback}/` facts. The C++
join's **entire JSON payload is byte-identical** to the published manifest,
including all components, exact fields, offsets, registrations, imports and
BusyBox assignments. The generated report views and field-owner table remain
unchanged. No hand-written component or owner list is used. Reproduction commands
are in `README.md`; the compiled join fixture test consumes real Clang IR/BTF
through both passes and covers typed registration, component members, versions,
BusyBox assignment, and unsigned offset bounds. The first comparison caught
i64-wrapped negative offsets being parsed as signed numbers; those accesses now
remain outside BTF size, matching the existing excluded-offset inventory.

| Generated metric | Before | C++ rerun | Change |
| --- | ---: | ---: | ---: |
| Versioned components | 1,605 | 1,605 | 0 |
| Single-source candidates | 1,113 | 1,113 | 0 |
| Shared/unresolved types | 482 | 482 | 0 |
| Table-only candidates | 10 | 10 | 0 |
| Assigned ops tables / typed | 1,001 / 999 | 1,001 / 999 | 0 |
| Unassigned ops tables | 1,619 | 1,619 | 0 |
| Typed / unresolved import edges | 17,083 / 213 | 17,083 / 213 | 0 |
| BusyBox assigned / multi-assigned | 584 / 256 | 584 / 256 | 0 |
| BusyBox unassigned (of 1,031) | 447 | 447 | 0 |
| BTF type names / layout records | 3,357 / 3,520 | 3,357 / 3,520 | 0 |
| Field candidates / ambiguous / no-writer | 6,444 / 2,390 / 874 | 6,444 / 2,390 / 874 | 0 |

Members per component remain median **2**, maximum **769**. Field-owner data
for U remains **9,708** version-bound rows; ambiguous rows have no owning
component. Candidate ownership does not establish exclusive ownership, alias
safety, synchronization or lifetime. The migration KVM trial above restores
normal and fault rollback while moving code production into C++/LLVM. This port
adds **zero** functions to R's unified end-to-end running count; a complete
unified cohort result remains unmeasured.

Raw: `results/m3-cpp-port-20261005/` (`discovery-comparison.json`,
`discovery-summary.json`, both pass logs, `discovery-tests.log`, field summary
and table). Large JSON and full pass facts stay in `.build/` and are reused.


## C++ metadata consumers and field report (2026-10-05)

`btf-versions --out -` emits JSON on stdout with counts on stderr, allowing
Python orchestration to consume C++ BTF reports without temporary data files or
Python type/version analysis. `tools/ownership/btf_report.py` launches that tool.
LK's legacy diagnostics (`route.py` and `package-plan.py`) now query it instead
of importing the removed discovery generator for M3 interface metadata. This
change covers the M3 metadata query; it does not port LK's other diagnostic
compiler operations. The C++ LK linker remains its separate product path.

The real Clang BTF tests compare file and streaming reports. On the matching
canonical image, all **3,520** layout records across **3,357** named types and
all **11,752** manifest interface symbols equal the published data. The image
has **20,536** BTF function names. Earlier prose called the 3,357 name keys
“layout entries”; this audit corrects that unit without changing any hashes.

`field_report.py` renders only the C++ summary. The generated field report now
instructs U to consume the TSV directly, removing its deleted Python accessor
reference. Counts remain **9,708** rows, **6,444** candidates, **2,390** ambiguous
with no selected owner, and **874** no-writer. Reproduction is in `README.md`.
Raw query comparison and tests: `results/m3-cpp-consumers-20261005/`.

Latest whole-IR census: `results/m3-cpp-port-20261005/`, **1,605** components,
**584/1,031** BusyBox assignments, **17,083** typed imports plus **213** unresolved.
All census deltas are **zero**. No new KVM execution is claimed for this metadata
integration; the last four-vCPU migration remains
`results/m3-cpp-migration-20261005/kvm/` (16 buffers, epochs 1/2/3 and normal/fault
rollback). Arena compatibility provides isolation, not verification. No unified
end-to-end running gain is measured.

## Pointer tag contracts (2026-10-05)

The C++ audit found a version collision: `btf_type_tag("user")` and
`btf_type_tag("rcu")` on scalar pointers produced the same field shape and
layout hash. Named struct pointees already retained tags; scalar, void and
anonymous pointees lost the tag name. The shared libbpf model now includes
TYPE_TAG names in those shapes and callable prototypes. This prevents a
changed pointer contract from silently binding or migrating as an unchanged
field. No verifier behavior or budget changes.

Real Clang BTF regression tests distinguish both tags, accept an added field
with the same tag and reject an implicit `user`→`rcu` migration. The canonical
E2/P fact join rerun corrects **142 named type versions**, **1,005 component
records**, **84 owned component versions** and **1,088 field rows**. Member
lists, BusyBox assignments, field statuses and selected owners are unchanged.
The earlier byte-identical comparisons above describe the initial port;
the published manifest and TSVs now contain these corrected contracts.

Counts remain **1,605 components**, **17,083 typed imports** plus **213
unresolved**, **584/1,031 BusyBox assignments** and **9,708 field rows**
(6,444 candidates, 2,390 ambiguous with no selected owner, 874 no-writer).
All tools sharing `btf_model.cpp`, including the C++ linker, inherit the fix
when rebuilt; cached field declarations must use the regenerated versions.

The four-vCPU KVM migration rerun passes with the corrected manifest: **16**
live pipe buffers, 40→48 bytes, publication epochs **1/2/3**, normal rollback
and fault after **8** entries each restoring **14** native bytes. Both trial
codes and guest status are zero. Guest Linux is
`7.1.8-00274-g94ef8c32f3d5-dirty`; BPF Clang is 18.1.3 and fixture GCC is
13.3.0. Arena compatibility provides isolation, not verification of the
migrated graph; original pipe methods remain native. This correction adds
**zero** measured composed BusyBox functions.

Raw: `results/m3-tag-contract-20261005/` (before/after collision reports,
manifest delta, build/test logs, regenerated field summary and `kvm/` guest
output). Large manifest and builds remain in reused `.build/` directories.

## Ops pointer aliases (2026-10-05)

A real Clang IR/BTF fixture exposed another C++ discovery gap: a typedef
around an ops-table pointer left its registration field unresolved, reducing
the assignment basis from an exact typed store to writer overlap. The join
now resolves BTF modifiers and typedefs before testing the pointer kind,
using the same libbpf type graph as its pointee resolution. Field shapes,
tags and version hashes remain intact. The regression retains both ordinary
and typedef pointer cases and passes through the E2/P LLVM passes.

The whole canonical join rerun is **byte-identical** to the published
manifest. Counts remain **1,605 components**, **584/1,031 BusyBox assignments**,
**17,083 typed imports** plus **213 unresolved**, and **9,708 field rows**;
all measured deltas are zero. The fixture's assignment basis improves from
`writer_overlap` to `typed_store`; no canonical component changes. The current
C++ discovery, field publication and migration runners contain no references
to the removed Python generators. Untracked restorations elsewhere in the
shared checkout are not part of this implementation.

Raw regression and canonical comparison: `results/m3-pointer-alias-20261005/`.
This static correction claims no new execution or unified running gain.
Latest real four-vCPU migration evidence remains
`results/m3-tag-contract-20261005/kvm/`: 16 live buffers and normal/fault
rollback. Arena compatibility provides isolation, not graph verification.

## Field consumer version binding (2026-10-05)

Workstream U's C++ field-declaration consumer checked struct/member BTF IDs, names
and scalar spans but copied M3's `type_version` without validating it.
The real Clang BTF regression reproduced stale ownership metadata producing
a declaration with an invalid version. The consumer now uses the shared
libbpf `BtfModel` and requires exactly one layout hash equal to the supplied
version before emitting a field candidate. Thus a change elsewhere in the
struct cannot silently reuse ownership from an earlier type version.
Ambiguous versions emit no declarations. This check binds candidate evidence
to the layout; it does not prove exclusive ownership or synchronization.

```sh
sh tools/componentizer/imports/build-cut-register.sh .build/m3-cpp-port/cut-authority
python3 tools/ownership/test_field_version_consumer.py \
  .build/m3-cpp-port .build/m3-cpp-port/cut-authority
```

The matching fixture still emits one field; its stale-version variant moves
from **one declaration to zero**. On the pinned canonical image and current
unified unit inventory filtered to all 1,031 BusyBox names, old and new C++
consumers emit **395 rows for 160 programs, byte-identical**, including the
loader's numeric declarations. These inputs differ from U's earlier inventory
with 307 rows / 142 programs; that difference is not credited to this fix.
The shared model's array-offset comparisons also use explicitly unsigned
positive strides so the consumer builds under its existing `-Werror` flags.

Latest whole-IR census remains **1,605 components**, **584/1,031 BusyBox
assignments**, **17,083 typed imports** plus **213 unresolved**, and **9,708
ownership rows**. All count deltas are zero; no new compiler admission or
composed running gain is claimed. Raw regression, before/after builds and
identical-input comparison: `results/m3-field-version-20261005/`.
Latest four-vCPU migration remains `results/m3-tag-contract-20261005/kvm/`:
16 live buffers and normal/fault rollback. Arena compatibility provides
isolation, not verification of the migrated graph.

## Canonical census 6506 (2026-10-05)

The C++ port is complete. The maintainer repinned the measured image and
BusyBox set to `20261005-6506dee40` (990 functions). The new orchestration
runner reads `experiments/m2-busybox-set/canonical.json`, snapshots the function
list, rebuilds and invokes the E2/P LLVM passes and C++ discovery/field tools,
and renders the published views. It clears prior M3 pass facts so facts from
two different images cannot silently merge. All analysis and type versions
remain in C++; no removed product Python generator is restored or called.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-6506-20261005
```

Both whole-IR passes and C++ publishers passed against the matching canonical
IR/BTF/ELF. Counts below compare different images/cohorts, not an isolated
compiler change; no compiled, verified or composed running increase is claimed.

| Measurement | Earlier pin | Current pin | Delta |
| --- | ---: | ---: | ---: |
| Components | 1,605 | 1,608 | +3 |
| Single-source candidates | 1,113 | 1,114 | +1 |
| Shared/unresolved components | 482 | 484 | +2 |
| Typed cross-component imports | 17,083 | 17,099 | +16 |
| Unresolved imports | 213 | 213 | 0 |
| BusyBox functions assigned | 584 / 1,031 | 566 / 990 | −18 assigned |
| Published field rows | 9,708 | 9,734 | +26 |
| Field owner candidates | 6,444 | 6,459 | +15 |
| Ambiguous field rows | 2,390 | 2,400 | +10 |
| Fields without writers | 874 | 875 | +1 |

The first run used pin `20261005-c58c6a6dc`: 1,608 components, 583/1,016
BusyBox assignments and 9,734 field rows. Its raw output remains in
`results/m3-census-current-20261005/`. The pin changed during the final audit,
so the runner was rerun on the 990-function pin. Component, import and field
counts are unchanged between those two runs; 17 fewer measured functions are
assigned. `census.json` records this second-run numeric comparison.

No ambiguous field selects an owner. U's generated field declarations must use
this image's BTF IDs and layout versions. Latest raw builds, pass logs, publisher
output and the captured pin are in `results/m3-census-6506-20261005/`. Large IR
facts and full JSON remain in reused `.build/m3-discovery-inputs` and
`.build/m3-cpp-port`; neither run builds a kernel or copies an image/IR.

The earlier four-vCPU live migration/rollback remains the execution evidence,
now archived in `results/m3-tag-contract-20261005.tar.gz`, member
`m3-tag-contract-20261005/kvm/guest.log`. It has not been rerun on this new pin.
Arena compatibility provides isolation, not verification of the migrated graph.

## Retaining census input across repins (2026-10-05)

The maintainer repinned the canonical image/set to `20261005-d93da09c4`,
with 1,028 measured functions. The runner previously saved canonical.json
but placed the measured list in the reused build directory: the captured pin
referenced a missing file in its raw directory, and a later run overwrote the
list. The runner now retains the small TSV beside the captured pin and makes
its `functions` path resolve there. Replaying the captured pin into a fresh
directory preserves the list byte for byte. This is orchestration only; all
component/type/ownership and migration production remains in C++/LLVM/libbpf.
No removed Python generator is restored, copied or invoked.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-d93d-20261005
```

The complete C++ census passed on the new matching IR/BTF/ELF. Compared with
the previous 990-function pin:

| Measurement | Previous | New | Delta |
| --- | ---: | ---: | ---: |
| Components | 1,608 | 1,608 | 0 |
| Typed / unresolved imports | 17,099 / 213 | 17,099 / 213 | 0 |
| BusyBox functions assigned | 566 / 990 | 587 / 1,028 | +21 assigned |
| Published field rows | 9,734 | 9,735 | +1 |
| Field owner candidates | 6,459 | 6,460 | +1 |
| Ambiguous field rows | 2,400 | 2,400 | 0 |
| Fields without writers | 875 | 875 | 0 |

The extra field is `ebpfos_component_call.step_active` from the native image;
its layout hash changes from `7e99017928f8eb2f4298169c0d543e2b46c794c78f1e79e38b70ddb01093209f`
to `d6269460775277f75975042d1915a29fc17aa68fc4e96bc3c1c2b497d53d4d6b`.
The C++ tools discover its writer and refresh all seven published fields of
that object version. U/LK consumers must regenerate declarations against it.
No ambiguous owner is selected. The assignment delta reflects the new
measured image/cohort. No compiler admission or composed running gain was
measured; the prior four-vCPU migration evidence remains historical.

Raw builds, pass and publisher logs, retained list, snapshot replay check and
output audit: `results/m3-census-d93d-20261005/` (about 148 KiB). Full facts and
JSON remain in the same reused `.build/` directories; no kernel build, image
or IR copy is added. `census.json` contains the numeric comparison.

## Publishing current field contracts: 5ed9 (2026-10-05)

The canonical pin moved to `20261005-5ed9fab6c`, with 993 measured functions.
The unchanged C++/LLVM/libbpf tools passed the complete census against its
matching IR/BTF/ELF. This step publishes generated component/type contracts
and field ownership input consumed by U/LK. The native image adds
`ebpfos_component_call.context_root`: its BTF layout version changes from
`d6269460775277f75975042d1915a29fc17aa68fc4e96bc3c1c2b497d53d4d6b` to
`6e6e6739665a033e115d15f9b3ff23c73fc2c50f697548769cea8f4385ee7082`.
All eight published fields of that type receive the new version; the writer
set also discovers the additional context-call fault writer/member. U/LK
consumers must regenerate declarations against this current layout.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-5ed9-20261005
```

Compared with the preceding d93 pin, components remain **1,608** and typed /
unresolved imports remain **17,099 / 213**. BusyBox assignments move from
**587/1,028 to 568/993** (−19 assigned across cohorts), with 244 functions
in multiple components and 425 unassigned. Field rows move **9,735→9,736**,
owner candidates **6,460→6,461**; ambiguous rows remain **2,400** and fields
without writers remain **875**. No ambiguous owner is selected.

The audit matches all 993 measured names to the manifest and confirms zero
ambiguous rows with owners. Raw builds, passes, publisher output, the retained
input list and audit are in `results/m3-census-5ed9-20261005/`. Large facts and
JSON reuse the existing build directories. No compiler code changed and no
compiler admission or composed running gain is credited to this image/cohort
refresh. The prior four-vCPU migration evidence remains historical; no retired
Python generators were restored or invoked.

## Publishing current caller-field contracts: 6566 (2026-10-05)

The canonical pin moved to `20261005-6566d5b6e`, with 1,020 measured
functions. The unchanged C++/LLVM/libbpf tools passed the complete census
against matching IR/BTF/ELF. The native image adds `caller` and `has_caller`
to `ebpfos_component_call`. C++ discovery identifies their readers/writers,
the additional component members and their common writer source. Its layout
hash changes from `6e6e6739665a033e115d15f9b3ff23c73fc2c50f697548769cea8f4385ee7082`
to `2321c96557ed0a09de628c8df1385771a83f310bcfa3d5f845cf3e72136e8ace`.
The generated manifest/ownership input for U/LK refreshes all ten fields and
the image-local BTF IDs. No hand-written component or field lists are added.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-6566-20261005
```

Compared with the 5ed pin, components remain **1,608**, with **17,099 typed**
and **213 unresolved** imports. BusyBox assignments move **568/993→582/1,020**
(+14 across cohorts), with 256 functions in multiple components and 438
unassigned. Field rows move **9,736→9,738** and owner candidates
**6,461→6,463**; **2,400 ambiguous** rows and **875 no-writer** rows remain.
No ambiguous row selects an owner. U/LK must regenerate declarations against
the current type version and image-local BTF IDs.

The audit matches all 1,020 measured names to the manifest and confirms zero
ambiguous rows with owners. Raw builds, passes, publisher output, retained
input and audit: `results/m3-census-6566-20261005/`. Large facts/JSON reuse
the existing build directories; no kernel build or IR/image copy is added.
Compiler code is unchanged, and no compiler admission or composed running
gain is credited to this image/cohort refresh. The four-vCPU migration
evidence remains historical. No retired Python generator was restored or invoked.

## Publishing current field bindings: a306 (2026-10-05)

The canonical pin moved to `20261005-a306306fe`, with 1,020 measured
functions. The unchanged C++/LLVM/libbpf tools passed the complete census
against matching IR/BTF/ELF. The generated manifest and ownership input
refresh image-local BTF IDs and observed access facts. `ebpfos_step_exit`
becomes an additional member/writer of `ebpfos_step_scope`, including its
`has_result` field. That layout version is unchanged and its shared ownership
remains unresolved; no owner is selected for an ambiguous field. U/LK must
regenerate declarations using the current image's type bindings.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-a306-20261005
```

Compared with the 6566 pin, components remain **1,608**, with **17,099 typed**
and **213 unresolved** imports. BusyBox assignments move **582/1,020→580/1,020**
(-2 across image cohorts), with **254** multi-component and **440** unassigned
functions. Field counts remain **9,738 rows**, **6,463 owner candidates**,
**2,400 ambiguous** and **875 without writers**. The audit matches all 1,020
measured names to the manifest and confirms zero ambiguous rows with owners.

Raw builds, passes, publisher output, retained input and audit are in
`results/m3-census-a306-20261005.tar.gz` (archived run directory). Large facts/JSON reuse existing build
directories; no kernel build or IR/image copy is added. This publishes
generated product contracts consumed by U/LK. Compiler code is unchanged;
no compiler admission or composed running gain is credited. Four-vCPU
migration evidence remains historical. No retired Python generator was
restored or invoked.

## Ownership regression fixture without IR parsing (2026-10-05)

`test_source_types_ir.py` now supplies each fixture function's debug scope
directly. It no longer extracts or rewrites IR function bodies with a Python
regular expression. The LLVM ownership pass still parses the fixture and
emits structured TSV; Python checks that output. The regression passes with
the current plugin, covering folded typedef recovery, conflicting and
incompatible views, and unsupported debug expressions.

This test-only change leaves product tools and the latest a306 census
unchanged: **1,608 components**, **580/1,020 assigned BusyBox functions**,
**9,738 field rows**, including **2,400 ambiguous** without a selected owner.
No new admission or KVM running result is measured.

## Publishing current import and ownership contracts: 4bce (2026-10-05)

Before rebuilding, M3 removed 438,252 KiB (428 MiB) of obsolete build
outputs, including completed migration guest images and earlier diagnostic
variants. Only `.build/m3-cpp-port` and `.build/m3-discovery-inputs` remain
for the active census. The remaining completed M3 result directory was
compressed to `.tar.gz`; recorded migration evidence remains available.
Cleanup details: `results/m3-disk-cleanup-20261005.json`.

The canonical pin moved to `20261005-4bce8dbbb`, with 997 measured functions.
The C++/LLVM/libbpf builds and complete ownership, ops-table, discovery and
field publication pipeline passed against matching IR/BTF/ELF. This step
publishes updated generated component imports and field writer facts for
U/LK, including the step-scope component's new typed import of
`bpf_ebpfos_component_fault`. Compiler source and all BTF layout versions
are unchanged. Whole-link local symbol suffixes changed in the new image;
those member references are regenerated rather than copied across images.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-4bce-20261005
```

Compared with a306, components remain **1,608**, typed imports move
**17,099→17,100** and unresolved imports remain **213**. BusyBox assignments
move **580/1,020→567/997** (-13 across image cohorts), with **243** functions
in multiple components and **430** unassigned. Field counts remain
**9,738 rows**, **6,463 owner candidates**, **2,400 ambiguous** and
**875 without writers**. The audit matches all 997 measured names to the
manifest, confirms zero ambiguous rows with owners, and checks that the
complete BTF type-version records match the previous pin.

Raw logs, captured pin/list and audit are archived in
`results/m3-census-4bce-20261005.tar.gz`. Full analysis facts and JSON remain
in reused build directories; no canonical image or IR copy is added.
No compiler admission or composed running gain is credited to this
image/cohort refresh. Four-vCPU migration evidence remains historical;
arena compatibility provides isolation, not verification. No retired
Python generator was restored or invoked.

## Publishing current type bindings and unresolved tables: 12ca (2026-10-05)

The canonical pin moved to `20261005-12cafedb2`, with 1,004 measured functions.
All C++ tool builds and the full LLVM ownership/ops-table census passed.
This step publishes generated component imports, exports and image-local
BTF IDs used by U/LK. All per-type layout hash sets remain unchanged;
field bindings still require this image's BTF IDs. Compiler source is
unchanged, and no retired Python generator was restored or invoked.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-12ca-20261005
```

Compared with 4bce, components remain **1,608** (1,114 single-source,
484 shared/unresolved, ten table-only). BusyBox assignments move
**567/997→571/1,004** (+4 across image cohorts), with **245** multi-component
and **433** unassigned functions. Typed/unresolved imports move
**17,100/213→17,121/190** (+21/-23). Binding-evidenced tables move
**1,005→994**, of which BTF-typed tables move **1,003→990**. Unassigned/tied
tables move **1,622→1,633**: the eleven newly unassigned tables carry
`no_exact_writer_overlap`, listed automatically in the audit and generated
manifest. Their prior assignments are not retained without current evidence.
Two other bound tables lose a resolved BTF table type.

Field publication remains **9,738 rows**, **6,463 owner candidates**,
**2,400 ambiguous** and **875 without writers**. The audit matches all 1,004
measured names to the manifest, finds zero ambiguous rows with selected owners,
and compares layout hash sets independently of image-local BTF IDs.
Raw builds, pass output, retained pin/list and audit are archived in
`results/m3-census-12ca-20261005.tar.gz`. The two active build directories
are reused; obsolete M3 outputs were already removed and completed results
archived before this build. No IR or image is copied into results.
No admission or composed running gain is credited to this image/cohort
refresh. Four-vCPU migration evidence remains historical; arena compatibility
provides isolation, not verification.

## Publishing current image bindings: 2608 (2026-10-05)

The canonical pin moved to `20261005-26081f95a`, with 991 measured functions.
All C++ tool builds and whole-IR ownership, ops inventory, discovery and field
publication passed against matching IR/BTF/ELF. Layout hash sets are unchanged,
but 3,362 type-name records carry changed image-local BTF bindings. All 1,608
component records refresh their bindings or local symbol references. This
step publishes those generated product contracts for U/LK; compiler source
is unchanged. No component, field or function list is hand-written.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-2608-20261005
```

Components remain **1,608**; typed/unresolved imports remain **17,121/190**.
Bound tables remain **994**, **990** typed, with **1,633** unassigned/tied.
BusyBox assignments move **571/1,004→565/991** (-6 across image cohorts),
with **241** multi-component and **426** unassigned functions. Field counts
remain **9,738 rows**, **6,463 owner candidates**, **2,400 ambiguous** and
**875 without writers**. The audit matches all 991 measured names to the
manifest, verifies no ambiguous row has a selected owner, and compares
layout hashes independently of image-local BTF IDs.

Raw logs, retained pin/list and audit are archived in
`results/m3-census-2608-20261005.tar.gz`. Only the two active M3 build
folders are reused; completed results are compressed and no image or IR
copy is added. No retired Python generators were restored or invoked.
No compiler admission or composed running gain is credited to this refresh.
Four-vCPU migration evidence remains historical; arena compatibility provides
isolation, not verification.

## Publishing executor layout changes and writer ambiguity: 9833 (2026-10-05)

The canonical pin moved to `20261005-983303c45`, with 1,013 measured
functions. All C++ tool builds and whole-IR ownership, ops inventory,
discovery and field publication passed against matching IR/BTF/ELF.
The native image adds `ebpfos_executor_root_role.null_args`, shifting later
members. Its BTF layout version changes from
`203bdf599d24a7474c1e287315d07e51bf6696d29204b5c849adeb3ef9323ddf` to
`01d483d6a78b10d415a66bab5a39578e09d80cf5ba8f9986b6a8b7b28dfdacf6`.
The containing bundle's inline role-array version changes automatically from
`48d45a0bd12354bf634458690b8a55c5395426ac8d5a853070ce68f4c2ae0e2d` to
`016ee0c85d6ab1727e791ddc3bd8ac1dad3db2b8572498edc249e41abe5eb728`.
U/LK must use these new versions and image-local BTF IDs. Compiler source is
unchanged; all membership, field and version records are generated.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-9833-20261005
```

Compared with 2608, components remain **1,608**, bound tables **994**
(**990** typed), and unassigned/tied tables **1,633**. Typed imports move
**17,121→17,130**; unresolved imports remain **190**. BusyBox assignments
move **565/991→579/1,013** (+14 across image cohorts), with **254**
multi-component and **434** unassigned functions.

Field publication moves **9,738→9,740 rows**, candidates **6,463→6,460**,
ambiguous **2,400→2,406**, and no-writer **875→874**. Newly observed
`bpf_subprog_info.args` and `name` fields add the two rows. Six previously
single-source fields gain writers from multiple sources and become ambiguous;
`postorder_start` gains a writer. All ambiguous rows publish no selected
owner. Bulk records move **12,407→12,418** across **1,632→1,633** functions.
The generated field delta and audit record those changes, match all 1,013
measured names, and identify the two changed layout hash sets.

Raw logs, captured pin/list, audit and field delta are archived in
`results/m3-census-9833-20261005.tar.gz`. The two active M3 build directories
are reused; completed results are compressed and no IR/image copy is added.
No retired Python generator was restored or invoked. No compiler admission or
composed running gain is credited to this image/cohort refresh. Four-vCPU
migration evidence remains historical; arena compatibility provides isolation,
not verification.

## Publishing current field/type bindings: c775 (2026-10-05)

The canonical pin moved to `20261005-c775e673d`, with 1,009 measured functions.
All C++ tool builds and the whole-IR ownership, ops inventory, discovery and
field publication passed against matching IR/BTF/ELF. All layout hash sets
remain unchanged, but 3,361 type-name records carry changed image-local
bindings, refreshing all 1,608 component records. This step publishes those
generated product contracts for U/LK. Compiler source is unchanged.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-c775-20261005
```

Components remain **1,608**; typed/unresolved imports **17,130/190**;
bound tables **994**, **990** typed, and unassigned/tied tables **1,633**.
BusyBox assignments move **579/1,013→574/1,009** (-5 across image cohorts),
with **247** multi-component and **435** unassigned functions. Field counts
remain **9,740 rows**, **6,460 owner candidates**, **2,406 ambiguous** and
**874 without writers**. The audit matches all 1,009 measured names to the
manifest, verifies no ambiguous row has a selected owner, and compares
layout hash sets independently of image-local BTF IDs.

Raw logs, retained pin/list and audit are archived in
`results/m3-census-c775-20261005.tar.gz`. The two active build directories
are reused; completed results are compressed and no image or IR copy is
added. No retired Python generator was restored or invoked. No compiler
admission or composed running gain is credited to this image/cohort refresh.
Four-vCPU migration evidence remains historical; arena compatibility provides
isolation, not verification.

## Publishing current native import contracts: 6dff (2026-10-05)

The canonical pin moved to `20261005-6dffecb30`, with 994 measured functions.
All C++ tool builds and whole-IR ownership, ops inventory, discovery and field
publication passed against matching IR/BTF/ELF. Type layout versions and
image-local type bindings are unchanged. One component's contract changes:
`ebpfos_component_call` gains typed native imports `_raw_spin_lock` and
`_raw_spin_unlock`, discovered from the new IR. These native imports do not
add cross-component import edges. This publishes the changed generated
product manifest for U/LK; compiler source is unchanged.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-6dff-20261005
```

Components remain **1,608**, cross-component typed/unresolved imports
**17,130/190**, bound tables **994** (**990** typed), and unassigned/tied
**1,633**. BusyBox assignments move **574/1,009→568/994** (-6 across image
cohorts), with **243** multi-component and **426** unassigned functions.
Field counts remain **9,740 rows**, **6,460 owner candidates**, **2,406
ambiguous**, and **874 without writers**. The audit matches all 994 measured
names, verifies no ambiguous owner is selected, and compares all layout hash
sets and type bindings. The native import delta is generated separately.

Raw logs, retained pin/list, audit and import delta are archived in
`results/m3-census-6dff-20261005.tar.gz`. The two active build directories
are reused; completed results are compressed and no IR/image copy is added.
No retired Python generator was restored or invoked. No compiler admission
or composed running gain is credited to this refresh. Four-vCPU migration
evidence remains historical; arena compatibility provides isolation,
not verification.

## Publishing regenerated image bindings: 5f84 (2026-10-05)

The canonical image revision moved to `20261005-6dffecb30-5f847271`, with
994 measured functions. Equal kernel revision and cohort size did not imply
equal IR/BTF/ELF or measured names. All C++ builds and the complete whole-IR
ownership, ops inventory, discovery and field publication passed on the new
inputs. Layout hash sets remain unchanged; 3,326 type-name records refresh
image-local BTF bindings, changing 1,594 component records. This publishes
those generated product contracts for U/LK; compiler source is unchanged.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-5f84-20261005
```

Components remain **1,608**; typed/unresolved imports **17,130/190**;
bound tables **994** (**990** typed), unassigned/tied **1,633**. BusyBox
assignments move **568/994→567/994** (-1 across image cohorts), with **242**
multi-component and **427** unassigned functions. Field publication remains
**9,740 rows**, **6,460 owner candidates**, **2,406 ambiguous**, and
**874 without writers**. The audit matches all 994 measured names, verifies
zero ambiguous rows with selected owners, and compares layout hash sets
independently of changed BTF IDs.

Raw logs, captured pin/list and audit are archived in
`results/m3-census-5f84-20261005.tar.gz`. Only the two active M3 build
directories are reused; completed results are compressed and no IR/image
copy is added. No retired Python generator was restored or invoked.
No compiler admission or composed running gain is credited to this refresh.
Four-vCPU migration evidence remains historical; arena compatibility provides
isolation, not verification.

## Publishing regenerated image bindings: 39fd (2026-10-05)

The canonical pin moved to `20261005-39fdd90f8`, with 981 measured
functions. The C++ builds and complete ownership, ops inventory, discovery
and field publication passed against its matching IR/BTF/ELF. Layout hash
sets remain unchanged; 3,362 type-name records refresh image-local BTF
bindings, changing all 1,608 component records. This publishes generated
product contracts for U/LK; compiler source is unchanged.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-39fd-20261005
```

Components remain **1,608** (1,114 single-source candidates, 484 shared or
unresolved, 10 table-only), median/max members **2/769**. Typed/unresolved
imports remain **17,130/190**; bound tables **994** (**990** typed),
unassigned/tied **1,633**. BusyBox assignments move **567/994→565/981**
(-2 across measured image cohorts), with **242** multi-component and
**416** unassigned functions. Field publication remains **9,740 rows**,
**6,460 owner candidates**, **2,406 ambiguous**, and **874 without writers**.
The audit matches all 981 measured names, verifies zero ambiguous rows with
selected owners, and compares layout hash sets independently of BTF IDs.

Raw logs, captured pin/list and audit are archived in
`results/m3-census-39fd-20261005.tar.gz`. Only the two retained M3 build
directories are reused, with completed results compressed and no IR/image
copy added. No retired Python generator was restored or invoked. This
static refresh measures no compiler admission or unified running gain.
Four-vCPU migration evidence remains historical; arena compatibility provides
isolation, not verification.

## Publishing regenerated image bindings: dc7d (2026-10-05)

The canonical pin moved to `20261005-dc7d3232d`, with 992 measured
functions. C++ builds and the complete whole-IR ownership, ops inventory,
discovery and field publication passed against matching IR/BTF/ELF.
Layout hash sets remain unchanged; 2,829 type-name records refresh image-local
BTF bindings, changing 1,530 component records. This publishes generated
product contracts for U/LK; compiler source is unchanged.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-dc7d-20261005
```

Components remain **1,608** (1,114 single-source candidates, 484 shared or
unresolved, 10 table-only), median/max members **2/769**. Typed/unresolved
imports remain **17,130/190**; bound tables **994** (**990** typed),
unassigned/tied **1,633**. BusyBox assignments move **565/981→566/992**
(+1 across measured image cohorts), with **242** multi-component and
**426** unassigned functions. Field publication remains **9,740 rows**,
**6,460 owner candidates**, **2,406 ambiguous**, and **874 without writers**.
The audit matches all 992 measured names, verifies zero ambiguous rows with
selected owners, and compares layout hash sets independently of BTF IDs.

Raw logs, captured pin/list and audit are archived in
`results/m3-census-dc7d-20261005.tar.gz`. Only the two retained M3 build
directories are reused, with completed results compressed and no IR/image
copy added. No retired Python generator was restored or invoked. This
static refresh measures no compiler admission or unified running gain.
Four-vCPU migration evidence remains historical; arena compatibility provides
isolation, not verification.

## Publishing changed native interface: dd9f (2026-10-05)

The canonical pin moved to `20261005-dd9ff6c42`, with 1,009 measured
functions. C++ builds and complete whole-IR ownership, ops inventory,
discovery and field publication passed against matching IR/BTF/ELF.
All layout hash sets and image-local type bindings are unchanged. Two
component import records (`btf` and `ebpfos_native_entry`) change because
`arch_prepare_bpf_call` gains a Boolean argument in both its BTF prototype
and LLVM signature. The generated component delta retains old/new contracts.
This publishes the updated product manifest for U/LK; compiler source is
unchanged.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-dd9f-20261005
```

Components remain **1,608** (1,114 single-source candidates, 484 shared or
unresolved, 10 table-only), median/max members **2/769**. Typed/unresolved
cross-component imports remain **17,130/190**; bound tables **994**
(**990** typed), unassigned/tied **1,633**. BusyBox assignments move
**566/992→578/1,009** (+12 across measured image cohorts), with **254**
multi-component and **431** unassigned functions. Field publication remains
**9,740 rows**, **6,460 owner candidates**, **2,406 ambiguous**, and
**874 without writers**. The audit matches all 1,009 measured names and
verifies zero ambiguous rows with selected owners.

Raw logs, captured pin/list, audit and component delta are archived in
`results/m3-census-dd9f-20261005.tar.gz`. Only the two retained M3 build
directories are reused, with completed results compressed and no IR/image
copy added. No retired Python generator was restored or invoked. This
static refresh measures no compiler admission or unified running gain.
Four-vCPU migration evidence remains historical; arena compatibility provides
isolation, not verification.

## Publishing regenerated image bindings: 0865 (2026-10-05)

The canonical image revision moved to `20261005-dd9ff6c42-0865d17a`,
with 1,027 measured functions. C++ builds and complete whole-IR ownership,
ops inventory, discovery and field publication passed against matching
IR/BTF/ELF. All layout hash sets are unchanged; 3,311 type-name records
refresh image-local BTF bindings, changing 1,589 component records. This
publishes generated product contracts for U/LK; compiler source is unchanged.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-0865-20261005
```

Components remain **1,608** (1,114 single-source candidates, 484 shared or
unresolved, 10 table-only), median/max members **2/769**. Typed/unresolved
imports remain **17,130/190**; bound tables **994** (**990** typed),
unassigned/tied **1,633**. BusyBox assignments move
**578/1,009→583/1,027** (+5 across measured image cohorts), with **254**
multi-component and **444** unassigned functions. Field publication remains
**9,740 rows**, **6,460 owner candidates**, **2,406 ambiguous**, and
**874 without writers**. The audit matches all 1,027 measured names,
verifies zero ambiguous rows with selected owners, and compares layout hash
sets independently of BTF IDs.

Raw logs, captured pin/list and audit are archived in
`results/m3-census-0865-20261005.tar.gz`. Only the two retained M3 build
directories are reused, with completed results compressed and no IR/image
copy added. No retired Python generator was restored or invoked. This
static refresh measures no compiler admission or unified running gain.
Four-vCPU migration evidence remains historical; arena compatibility provides
isolation, not verification.

## Publishing regenerated image bindings: i-arrays (2026-10-05)

The canonical image moved to `20261005-dd9ff-i-arrays`, with 1,062
measured functions. C++ builds and complete whole-IR ownership, ops inventory,
discovery and field publication passed against matching IR/BTF/ELF.
All layout hash sets are unchanged; 3,362 type-name records refresh
image-local BTF bindings, changing all 1,608 component records. This
publishes generated product contracts for U/LK; compiler source is unchanged.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-i-arrays-20261005
```

Components remain **1,608** (1,114 single-source candidates, 484 shared or
unresolved, 10 table-only), median/max members **2/769**. Typed/unresolved
imports remain **17,130/190**; bound tables **994** (**990** typed),
unassigned/tied **1,633**. BusyBox assignments move
**583/1,027→599/1,062** (+16 across measured image cohorts), with **262**
multi-component and **463** unassigned functions. Field publication remains
**9,740 rows**, **6,460 owner candidates**, **2,406 ambiguous**, and
**874 without writers**. The audit matches all 1,062 measured names,
verifies zero ambiguous rows with selected owners, and compares layout hash
sets independently of BTF IDs.

Raw logs, captured pin/list and audit are archived in
`results/m3-census-i-arrays-20261005.tar.gz`. Only the two retained M3 build
directories are reused, with completed results compressed and no IR/image
copy added. No retired Python generator was restored or invoked. This
static refresh measures no compiler admission or unified running gain.
Four-vCPU migration evidence remains historical; arena compatibility provides
isolation, not verification.

## Publishing changed native imports: 636e (2026-10-05)

The canonical pin moved to `20261005-636e0e8a3`, with 990 measured
functions. C++ builds and complete whole-IR ownership, ops inventory,
discovery and field publication passed against matching IR/BTF/ELF.
All layout hash sets and image-local type bindings are unchanged. One
component record changes: `ebpfos_step_scope` gains typed native imports
for `_raw_spin_lock` and `_raw_spin_unlock`, including the `raw_spinlock`
layout version. The generated component delta retains the exact contracts.
This publishes the updated product manifest for U/LK; compiler source is
unchanged.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-636e-20261005
```

Components remain **1,608** (1,114 single-source candidates, 484 shared or
unresolved, 10 table-only), median/max members **2/769**. Typed/unresolved
cross-component imports remain **17,130/190**; bound tables **994**
(**990** typed), unassigned/tied **1,633**. BusyBox assignments move
**599/1,062→567/990** (-32 across measured image cohorts), with **243**
multi-component and **423** unassigned functions. Field publication remains
**9,740 rows**, **6,460 owner candidates**, **2,406 ambiguous**, and
**874 without writers**. The audit matches all 990 measured names and
verifies zero ambiguous rows with selected owners.

Raw logs, captured pin/list, audit and component delta are archived in
`results/m3-census-636e-20261005.tar.gz`. Only the two retained M3 build
directories are reused, with completed results compressed and no IR/image
copy added. No retired Python generator was restored or invoked. This
static refresh measures no compiler admission or unified running gain.
Four-vCPU migration evidence remains historical; arena compatibility provides
isolation, not verification.

## Publishing changed layout versions: 09ec (2026-10-05)

The canonical pin moved to `20261005-09ec4fd40`, with 1,008 measured
functions. C++ builds and complete whole-IR ownership, ops inventory,
discovery and field publication passed against matching IR/BTF/ELF.
The `ebpfos_executor_root_role` layout adds `pointer_value_percpu` at bit
640 with type `ptr(type_tag percpu(void))`, growing from 80 to 88 bytes.
Its version changes from `01d483d6a78b10d415a66bab5a39578e09d80cf5ba8f9986b6a8b7b28dfdacf6`
to `32bf9cf5e81e3f06d5dab241d55103ef4dc8bd558b0ff6dd2f351ac9d0e1d729`.
The containing `ebpfos_executor_root_bundle` flexible-array element layout
changes its version from `016ee0c85d6ab1727e791ddc3bd8ac1dad3db2b8572498edc249e41abe5eb728`
to `68317c15ce05c1d673c8166e1706e748503c381ebf261f95e75e9c15e0545bba`;
the bundle's fixed size remains 72 bytes. All other layout hash sets are
unchanged. 3,362 type-name records refresh image bindings, changing all
1,608 component records. The generated layout delta retains the old/new
BTF fields and versions. This publishes product contracts for U/LK;
compiler source is unchanged.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-09ec-20261005
```

Components remain **1,608** (1,114 single-source candidates, 484 shared or
unresolved, 10 table-only), median/max members **2/769**. Typed/unresolved
imports remain **17,130/190**; bound tables **994** (**990** typed),
unassigned/tied **1,633**. BusyBox assignments move **567/990→578/1,008**
(+11 across measured image cohorts), with **253** multi-component and
**430** unassigned functions. Field publication remains **9,740 rows**,
**6,460 owner candidates**, **2,406 ambiguous**, and **874 without writers**.
An additional read offset at bit 2,688 of nominal `bpf_array` equals its
fixed BTF size and stays excluded from field ownership; excluded offsets
move 99→100. Such offsets are layout evidence, not a native memory-error claim.
The audit matches all 1,008 measured names and verifies zero ambiguous rows
with selected owners.

Raw logs, captured pin/list, audit and layout delta are archived in
`results/m3-census-09ec-20261005.tar.gz`. The two retained M3 build
directories are reused; completed scratch facts and uncompressed manifest
are removed after publication. No IR/image copy is added, and no retired
Python generator was restored or invoked. This static refresh measures no
compiler admission, unified running gain or live migration on the new pin.
Four-vCPU migration evidence remains historical; arena compatibility provides
isolation, not verification.

## Publishing regenerated image bindings: 9acf (2026-10-05)

The canonical pin moved to `20261005-9acfc86b3`, with 981 measured
functions. C++ builds and complete whole-IR ownership, ops inventory,
discovery and field publication passed against matching IR/BTF/ELF.
All layout hash sets are unchanged; 3,362 type-name records refresh
image-local BTF bindings, changing all 1,608 component records. This
publishes generated product contracts for U/LK; compiler source is unchanged.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-9acf-20261005
```

Components remain **1,608** (1,114 single-source candidates, 484 shared or
unresolved, 10 table-only), median/max members **2/769**. Typed/unresolved
imports remain **17,130/190**; bound tables **994** (**990** typed),
unassigned/tied **1,633**. BusyBox assignments move **578/1,008→564/981**
(-14 across measured image cohorts), with **241** multi-component and
**417** unassigned functions. Field publication remains **9,740 rows**,
**6,460 owner candidates**, **2,406 ambiguous**, and **874 without writers**.
Excluded nominal BTF offsets remain 100. The audit matches all 981 measured
names, verifies zero ambiguous rows with selected owners, and compares layout
hash sets independently of BTF IDs.

Raw logs, captured pin/list and audit are archived in
`results/m3-census-9acf-20261005.tar.gz`. The two retained M3 build
directories are reused; completed scratch facts and uncompressed manifest
are removed after publication. No IR/image copy is added, and no retired
Python generator was restored or invoked. This static refresh measures no
compiler admission, unified running gain or live migration on the new pin.
Four-vCPU migration evidence remains historical; arena compatibility provides
isolation, not verification.

## Publishing changed runtime layouts: 2d3e (2026-10-06)

The canonical pin moved to `20261006-2d3e88d9f`, with 1,012 measured
functions. C++ builds and complete whole-IR ownership, ops inventory,
discovery and field publication passed against matching IR/BTF/ELF.
Six layout versions change: `ebpfos_component_call`,
`ebpfos_executor_root_bundle`, `ebpfos_executor_root_role`,
`ebpfos_function_result_scope`, `ebpfos_native_entry`, and `ebpfos_step_scope`.
The call layout removes `lease`, adds `wide_result`, and shrinks 224→192
bytes. The root role adds `wide_result`, `pointer_owned` and `native_func_id`
within its existing 88-byte layout; its containing bundle version changes.
The native entry adds `wide_result`. Step scope adds `pointer_owned` and
`result_high`, moving `size` and `state` within its 128-byte layout; the
containing function result scope version changes too. Other layout hash
sets are unchanged. 3,362 type-name records refresh image bindings, changing
all 1,608 component records. Generated layout and field-status deltas retain
the exact evidence. This publishes product contracts for U/LK; compiler
source is unchanged.

```sh
python3 archive/experiments/m3-components/rerun.py \
  --run results/m3-census-2d3e-20261006
```

Components remain **1,608** (1,114 single-source candidates, 484 shared or
unresolved, 10 table-only), median/max members **2/769**. Typed/unresolved
imports move **17,130/190→17,138/190** (+8 typed imports); bound tables
remain **994** (**990** typed), unassigned/tied **1,633**. BusyBox assignments
move **564/981→579/1,012** (+15 across measured image cohorts), with **251**
multi-component and **433** unassigned functions. Bulk field records move
12,418→12,442 across 1,633→1,636 functions. Field publication moves
**9,740→9,743 rows**: **6,460 owner candidates** unchanged,
**2,406→2,409 ambiguous**, and **874 without writers** unchanged.
`bpf_tramp_run_ctx.bpf_cookie`, `bpf_tramp_run_ctx.saved_run_ctx` and
`btf_func_model.ret_size` move from candidates to ambiguous due to multiple
writer sources; all three now select no owner. The removed call `lease`
row and four new runtime field candidates give a net three added rows.
Excluded nominal BTF offsets remain 100. The audit matches all 1,012
measured names and verifies zero ambiguous rows with selected owners.

Raw logs, captured pin/list, audit and deltas are archived in
`results/m3-census-2d3e-20261006.tar.gz`. M3 scripts have no global lock,
queue or worker cap; their original four-vCPU, 2 GiB KVM fixture configuration
remains. The two retained build directories are reused; completed scratch
facts and uncompressed manifest are removed after publication. No IR/image
copy is added, and no retired Python generator was restored or invoked.
This static refresh measures no compiler admission, unified running gain or
live migration on the new pin. Four-vCPU migration evidence remains
historical; arena compatibility provides isolation, not verification.
