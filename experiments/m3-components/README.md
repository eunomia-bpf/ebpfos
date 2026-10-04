# Whole-IR component discovery

`manifest.json.gz` is generated from the pinned canonical Clang 18.1.3
linked IR and matching image BTF in `/workspaces/canonical/20261004-f696333e3/`.
It contains BTF struct layout versions, exact writer sets, associated ops
tables, member functions, typed exports and imports, read/write type-version
sets, and all 1,031 BusyBox function assignments. `REPORT.md` and the TSV
views are generated from that manifest.

Reproduce with LLVM 18 and the local matching-image `bpftool`:

```sh
run=results/m3-component-discovery-20261004
canon=/workspaces/canonical/20261004-f696333e3
mkdir -p "$run/ownership-whole" "$run/ops-source"
sh tools/ownership/build-ir-pass.sh "$run/ownership-whole.so"
sh tools/componentizer/plan/build.sh "$run/inventory-source.so"
E2_WHOLE_IR=1 E2_OWNERSHIP_DIR="$PWD/$run/ownership-whole" \
  opt -load-pass-plugin="$run/ownership-whole.so" -passes='default<O0>' \
  -disable-output "$canon/linked-ir.bc"
P_PLAN_DIR="$PWD/$run/ops-source" \
  opt -load-pass-plugin="$run/inventory-source.so" -passes='default<O0>' \
  -disable-output "$canon/linked-ir.bc"
python3 tools/componentizer/discovery/generate.py \
  --ownership "$run/ownership-whole" --ops "$run/ops-source" \
  --btf "$canon/vmlinux.btf" --bpftool .build/tools/s-bpftool/bpftool \
  --busybox experiments/m2-busybox-set/canonical-executed.tsv \
  --out experiments/m3-components/manifest.json.gz
python3 tools/componentizer/discovery/report.py \
  experiments/m3-components/manifest.json.gz experiments/m3-components
```

The analyzer admits only exact E2 field accesses as writer evidence. It keeps
unversioned LLVM type names and tables with tied or absent writer overlap out
of assigned components. A single writer source is a discovery candidate, not
proof of exclusive ownership; aliases, pointer escapes, synchronization and
lifetime remain separate obligations. No KVM execution is implied by this
static inventory.
