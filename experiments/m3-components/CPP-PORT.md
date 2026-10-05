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
  --manifest experiments/m3-components/manifest.json.gz \
  --btf /workspaces/canonical/20261004-f696333e3/vmlinux.btf \
  --elf /workspaces/canonical/20261004-f696333e3/vmlinux \
  --out results/m3-cpp-port-20261005/field-ownership.tsv \
  --summary results/m3-cpp-port-20261005/field-summary.json
python3 tools/ownership/test_btf_cpp.py .build/m3-cpp-port
```

All **3,357** named BTF layout entries equal the retained manifest's entries;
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
  sh experiments/m3-components/run-pipe-version-kvm.sh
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
| BTF named layout entries | 3,357 | 3,357 | 0 |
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
