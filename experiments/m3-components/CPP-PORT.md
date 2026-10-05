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

The existing full census is retained output from the retired generator,
not a new C++ discovery run: **1,605** candidates; median two functions,
maximum 769; **1,001** assigned tables, 999 typed; **17,083** typed imports,
213 unresolved; **584/1,031** BusyBox functions assigned. All counts unchanged.
Ownership is candidate evidence, not a synchronization, lifetime or exclusivity
proof. The E2/P component join and LLVM migration emission remain to port.
No new KVM execution or unified running count is claimed by this static step.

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
