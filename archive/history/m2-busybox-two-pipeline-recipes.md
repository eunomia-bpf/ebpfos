# Retired BusyBox census recipes

These describe the former two-pipeline measurements; they do not produce the unified headline.

# Minimal BusyBox execution set

## Current canonical cohort

The current set is the 1,031-function matching-image trace on Linux
`f696333e3`. [STATUS.md](../../experiments/m2-busybox-set/STATUS.md) gives its KVM result and
[canonical.json](../../experiments/m2-busybox-set/canonical.json) fixes the image, linked IR, linker map, BTF,
config, guest features and compiler input paths under
`/workspaces/canonical/20261004-f696333e3/`. The previous 999-function cohort
is archived under `cohorts/999-515e6c58c/`; its counts have a different
denominator. `canonical.py` checks the current image and IR before each
`run-current.sh` census.

`run-current.sh` now uses the per-function native-callee cut by default. It
reads the matching-image native addresses, guest feature bits and KOperation
IDs from `canonical.json`, and enables section conventions. Pass the manifest's
`ir`, `image`, `bound_pairs` and `p_source_table` paths as its first four
arguments, followed by a fresh raw output directory. Pin `M2_PASS_REVISION`,
`M2_DRIVER_REVISION` and `M2_ROOT_REVISION` to one committed revision for a
reproducible round. Set `M2_CUT_NATIVE_CALLEES=0` for the whole-closure
comparison; the first closure baseline pinned all three revisions to
`b691a797`. An optional `M2_TYPED_DISPATCH_PLUGIN` selects a built workstream I
pass; the cut otherwise builds it from `M2_PASS_REVISION`.

The current manifest supplies all 16 KOperation IDs discovered in this image
and the frozen `cc0b1e61` libbpf archive. The census compiles first, exports
map linkage using U's loader metadata repair, and loads with a private copy
of that archive in every KVM batch. `M2_LIBBPF_STATIC` chooses a different
archive for an explicitly labelled loader comparison. The image and cohort
remain fixed. `M2_SECTION_PLUGIN` permits a separate section-pass comparison
while keeping the remaining compiler snapshot unchanged.

The recipes below document earlier measurement cohorts and their historical
inputs.

The kernel is the pinned `72237ebe70b95811fec4451d6a0c3fa141b6841c`
source, archived outside the shared checkout. `configs/busybox-minimal.config`
keeps networking and block disabled and enables ACPI so all four KVM vCPUs
come online. `trace.config` adds the upstream function tracer and kallsyms.

```sh
mkdir -p /tmp/busybox-kernel-src
git -C kernel archive 72237ebe70b95811fec4451d6a0c3fa141b6841c |
  tar -x -C /tmp/busybox-kernel-src
KERNEL_OUT=/tmp/busybox-trace-build \
  EXTRA_CONFIG="$PWD/experiments/m2-busybox-set/trace.config" \
  ./scripts/build-busybox-kernel.sh /tmp/busybox-kernel-src 4
./experiments/m2-busybox-set/run.sh \
  /tmp/busybox-trace-build/arch/x86/boot/bzImage \
  results/m2-busybox-set-20261001
python3 experiments/m2-busybox-set/analyze.py \
  --raw results/m2-busybox-set-20261001 \
  --vmlinux /tmp/busybox-trace-build/vmlinux \
  --baseline results/m2-whole-kernel-20261001/vmlinux/coverage.tsv \
  --trace-kernel-revision 72237ebe70b95811fec4451d6a0c3fa141b6841c \
  --report experiments/m2-busybox-set/joined.md
```

`run.sh` turns function tracing on immediately after `/init` mounts tracefs,
runs `busybox sh -c 'echo EBPFOS | cat; cat /hello'`, then turns it off. It
exports the trace as gzip/base64 over the serial console after tracing stops.
`analyze.py` decodes the trace, rejects missing workload markers or per-CPU
overruns, resolves each function address through the traced `vmlinux` DWARF,
and joins exact symbol names to the earlier vmlinux LTO census. The trace
window excludes kernel startup and the initial tracefs mounts. ftrace cannot
see inline, assembly or uninstrumented functions, so the count is a lower
bound. The earlier compiler/verifier outcomes are comparisons across kernel
configurations and revisions, not verdicts for this traced image.

Raw console, decoded trace, per-function join and image hash are under
`results/m2-busybox-set-20261001/`; the tracked aggregate is `joined.md`.

To rank x86 operations in the executed set, run
`sh experiments/m2-busybox-set/run-frontier.sh`. The script extends P's
measured form table with every exact form in the saved LTO inventory, invokes
the current KOperation generator, and traverses each traced function's
same-IR direct-call closure. `frontier.md` ranks forms by exact-joined
functions affected and by closures with only one distinct unmapped form.
Raw per-function, per-form, catalog and generated-table rows go under
`results/m2-busybox-frontier-20261001/`. This is preflight analysis;
compiler and verifier counts remain those in `joined.md`.

The selected compiler rerun uses the saved LTO IR and matching guest image:

```sh
sh experiments/m2-busybox-set/run-current.sh \
  results/m2-whole-kernel-20261001/vmlinux-ir.bc \
  /tmp/ebpfos-m2-lto-20261001/build/arch/x86/boot/bzImage \
  results/u-imports-final-20261001/pairs.tsv \
  results/m2-busybox-frontier-20261001/generator/lowering-table.tsv \
  /tmp/ebpfos-m2-busybox-current-20261001
test -e results/m2-busybox-current-20261001 || \
  ln -s /tmp/ebpfos-m2-busybox-current-20261001 results/m2-busybox-current-20261001
python3 experiments/m2-busybox-set/analyze-current.py \
  --executed results/m2-busybox-set-20261001/executed-functions.tsv \
  --rerun results/m2-busybox-current-20261001 \
  --table results/m2-busybox-frontier-20261001/generator/lowering-table.tsv \
  --report experiments/m2-busybox-set/current.md
```

`run-current.sh` writes the exact-joined names into a function file and pins
the current committed pass revision. On resume it reuses the saved revision
and retries incomplete compiler cases. `analyze-current.py` checks all selected
rows and four-vCPU guest completion before comparing subsystem counts and
first failures. The rerun uses the saved IR/image, not the traced BusyBox
image; `current.md` describes the comparison and its limits.

For the canonical matching-image set, set `M2_TYPED_DISPATCH_PLUGIN` to workstream I's
built pass and `M2_NATIVE_ADDRESSES` to the native symbol-address table for
that exact guest image before invoking `run-current.sh`. This selects the
typed-dispatch adapter before the ordinary ABI pass for both the initial and
BTF-retry batches. `record-round.py` checks the original linked IR recorded by
the adapter; ordinary rounds continue through the standard driver.
For an indirect-adapter round, `native_calls` includes expanded candidate
edges, so `record-round.py` omits the ordinary static native-site sum.

For a full-set selection assembled from guest-tested cut variants,
`summarize-selection.py` audits every chosen object's exact-image guest case.
Pass `--reconcile-from RUN --output RAW_OUT` to select an additional variant
only when that case logged both `LOAD_RESULT 0` and a zero case return. This
recovers successful loads whose `PROGRAM PASS` line was interrupted by console
output; the output holds a new coverage and binding table and reuses the
already tested objects.
Pass `--full-load RAW_LOAD` when the selected objects have also been loaded
together in fresh pinned-image KVM batches; it compares every compiled
root's verdict and independently checks the successful guest cases.

## Matching-image LTO execution set

`same-image.md` removes the trace-to-LTO configuration mismatch. Build a
traced Clang LTO image from the pinned gitlink with `prepare.py --no-modules`
and the trace-enabled `.config` from the first recipe:

```sh
python3 tools/componentizer/whole_kernel/prepare.py \
  --out /tmp/ebpfos-m2-busybox-lto-20261001 \
  --config /tmp/busybox-trace-build/.config \
  --gitlink 860ca4a0b403a18ce27a7244d7084b8bd0f6fff5 \
  --no-modules --jobs 4
mkdir -p /tmp/ebpfos-m2-busybox-same-image-20261002
ln -s /tmp/ebpfos-m2-busybox-same-image-20261002 \
  results/m2-busybox-same-image-20261002
sh experiments/m2-busybox-set/run.sh \
  /tmp/ebpfos-m2-busybox-lto-20261001/build/arch/x86/boot/bzImage \
  results/m2-busybox-same-image-20261002/trace
```

Inventory, join, table generation and selected compilation use the same
linked IR and pinned compiler pass revision:

```sh
raw=results/m2-busybox-same-image-20261002
build=/tmp/ebpfos-m2-busybox-lto-20261001
revision=d9d9aace1c202d0658e1e014aeefa3e434b937c0
sh tools/componentizer/whole_kernel/build.sh "$raw/split"
"$raw/split" --input "$build/lto-vmlinux.o.0.4.opt.bc" --out "$raw/inventory"
python3 experiments/m2-busybox-set/analyze.py --raw "$raw/trace" \
  --vmlinux "$build/build/vmlinux" --baseline "$raw/inventory/functions.tsv" \
  --trace-kernel-revision 860ca4a0b403a18ce27a7244d7084b8bd0f6fff5 \
  --report "$raw/prejoin.md"
python3 - "$revision" "$raw" <<'PY'
import pathlib, sys
sys.path.insert(0, 'tools/componentizer/whole_kernel')
from run import snapshot_plugin
out = pathlib.Path(sys.argv[2])
snapshot_plugin(sys.argv[1], 'tools/componentizer/plan/x86_ir_pass.cpp',
                out / 'p.so', out / 'p-build.log')
PY
P_X86_RECORD="$raw/whole-forms.tsv" opt -load-pass-plugin="$raw/p.so" \
  -passes=p-x86-inventory -disable-output "$build/lto-vmlinux.o.0.4.opt.bc"
git show "$revision:tools/componentizer/plan/koperation_generate.py" \
  > "$raw/koperation_generate.py"
python3 experiments/m2-busybox-set/frontier.py \
  --executed "$raw/trace/executed-functions.tsv" --census "$raw" \
  --base-table archive/experiments/p-planner/x86-asm-table.tsv \
  --generator "$raw/koperation_generate.py" --out "$raw/frontier" \
  --report "$raw/frontier.md"
sh tools/componentizer/plan/koperation_image_ids.sh \
  "$build/build/arch/x86/boot/bzImage" > "$raw/koperation-ids.tsv"
M2_PASS_REVISION="$revision" M2_KOP_IDS="$raw/koperation-ids.tsv" \
  sh experiments/m2-busybox-set/run-current.sh \
  "$build/lto-vmlinux.o.0.4.opt.bc" "$build/build/arch/x86/boot/bzImage" \
  results/u-imports-final-20261001/pairs.tsv \
  "$raw/frontier/generator/lowering-table.tsv" "$raw/current-asm" \
  "$raw/trace/executed-functions.tsv"
```

The final same-image join is:

```sh
python3 experiments/m2-busybox-set/analyze.py \
  --raw results/m2-busybox-same-image-20261002/trace \
  --vmlinux /tmp/ebpfos-m2-busybox-lto-20261001/build/vmlinux \
  --baseline results/m2-busybox-same-image-20261002/current-asm/coverage.tsv \
  --trace-kernel-revision 860ca4a0b403a18ce27a7244d7084b8bd0f6fff5 \
  --same-image --report experiments/m2-busybox-set/same-image.md
```

`--same-image` checks the trace and verifier guest image hashes. The raw
intermediate inventories, generated table, compiler logs and guest logs are
under `results/m2-busybox-same-image-20261002/`. The report counts verifier
admission for synthetic entries, not live component execution.

## Repeated execution-set rounds

The original raw trace under `/tmp` was lost in the workspace restart. The
durable `results/m2-busybox-frontier-20261001/executed-frontier.tsv` retains
all 1,077 exact-joined names and their trace event counts. For each new
committed compiler or KOperation revision, run one fresh directory:

```sh
python3 experiments/m2-busybox-set/rerun.py \
  --ir /path/to/lto-vmlinux.o.0.4.opt.bc \
  --image /path/to/matching/arch/x86/boot/bzImage \
  --out results/m2-busybox-cycle-YYYYMMDD/round-REVISION
```

The driver joins preserved names to the supplied IR, generates the exact-form
KOperation table, compiles each matched function with the committed pass
sources, and loads emitted objects in real four-vCPU KVM batches on the
matching image. It updates `joined.md` and `current.md` only after every
selected result and guest batch completes. `current.md` ranks first failures
and single-form x86 blockers; raw compiler, form and guest logs stay under the
round directory. A new image may match fewer than 1,077 names; the report
states the matched denominator and lists missing names in `unmatched.txt`.
