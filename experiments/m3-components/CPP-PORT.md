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
