#!/bin/sh
set -eu

if [ "$#" -ne 5 ]; then
  echo "usage: $0 LINKED_IR BZIMAGE BOUND_PAIRS KOP_TABLE RAW_OUT" >&2
  exit 2
fi
root=${M2_RUN_CURRENT_ROOT:-$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)}
# The shared checkout can change while a guest runs. Keep this shell's input
# stable so a later edit cannot move its read position into a different block.
if [ "${M2_RUN_CURRENT_SNAPSHOT:-0}" != 1 ]; then
  mkdir -p "$5"
  cp "$0" "$5/run-current.sh"
  M2_RUN_CURRENT_ROOT=$root M2_RUN_CURRENT_SNAPSHOT=1 \
    exec sh "$5/run-current.sh" "$@"
fi
manifest=$root/experiments/m2-busybox-set/canonical.json
canonical_input() {
  python3 - "$manifest" "$1" <<'PY'
import json
import sys
print(json.load(open(sys.argv[1]))[sys.argv[2]])
PY
}
M2_CUT_NATIVE_CALLEES=${M2_CUT_NATIVE_CALLEES:-1}
case $M2_CUT_NATIVE_CALLEES in
  0|1) ;;
  *) echo "M2_CUT_NATIVE_CALLEES must be 0 or 1" >&2; exit 2 ;;
esac
M2_NATIVE_ADDRESSES=${M2_NATIVE_ADDRESSES:-$(canonical_input native_addresses)}
M2_KOP_IDS=${M2_KOP_IDS:-$(canonical_input koperation_ids)}
M2_LIBBPF_STATIC=${M2_LIBBPF_STATIC:-$(canonical_input libbpf_static)}
M2_SECTION_CONVENTIONS=${M2_SECTION_CONVENTIONS:-1}
if [ "$M2_SECTION_CONVENTIONS" = 1 ]; then
  M2_SECTION_FEATURES=${M2_SECTION_FEATURES:-$(canonical_input feature_bits)}
fi
ir=$1
image=$2
pairs=$3
table=$4
raw=$5
mkdir -p "$raw"
if [ ! -e "$raw/bound-pairs.tsv" ]; then
  cp "$pairs" "$raw/bound-pairs.tsv"
fi
pairs=$raw/bound-pairs.tsv
if [ ! -e "$raw/source-p-table.tsv" ]; then
  cp "$table" "$raw/source-p-table.tsv"
fi
table=$raw/source-p-table.tsv
if [ -f "$raw/coverage.tsv" ]; then
  source_revision=$(python3 - "$raw/inputs.json" <<'PY'
import json
import sys
print(json.load(open(sys.argv[1]))["revision"])
PY
  )
else
  source_revision=${M2_PASS_REVISION:-$(git -C "$root" rev-parse HEAD)}
fi
for source in asm_lifter.h mc_form_probe.cpp koperation_generate.py; do
  if [ ! -e "$raw/$source" ]; then
    git -C "$root" show "$source_revision:tools/componentizer/plan/$source" > "$raw/$source"
  fi
done
printf '%s\n' "$source_revision" > "$raw/compiler-source-revision.txt"
if [ -n "${M2_KOP_IDS:-}" ]; then
  if [ ! -e "$raw/koperation-ids.tsv" ]; then
    cp "$M2_KOP_IDS" "$raw/koperation-ids.tsv"
  fi
  M2_KOP_IDS=$raw/koperation-ids.tsv
fi
if [ -n "${M2_SECTION_FEATURES:-}" ]; then
  if [ "${M2_SECTION_CONVENTIONS:-0}" != 1 ]; then
    echo "M2_SECTION_FEATURES requires M2_SECTION_CONVENTIONS=1" >&2
    exit 2
  fi
  if [ ! -e "$raw/section-features.tsv" ]; then
    cp "$M2_SECTION_FEATURES" "$raw/section-features.tsv"
  fi
  M2_SECTION_FEATURES=$raw/section-features.tsv
fi
cache_dir=$root/.build/m2-busybox-canonical
python3 "$root/experiments/m2-busybox-set/canonical.py" \
  --ir "$ir" --image "$image" --cache-dir "$cache_dir" \
  --functions-out "$raw/functions.txt"
ir=$cache_dir/linked-ir.bc
image=$cache_dir/image.bzImage
python3 "$root/experiments/m2-busybox-set/apply-lowerings.py" \
  --table "$table" \
  --rules "$root/experiments/m2-busybox-set/effect-lowerings.json" \
  --output "$raw/p-table.tsv"
clang++ "$raw/mc_form_probe.cpp" \
  -o "$raw/mc-form-probe" \
  $(llvm-config --cxxflags --ldflags --libs core mc mcparser) -Wl,-z,defs
python3 "$raw/koperation_generate.py" \
  --table "$raw/p-table.tsv" --out "$raw/ready-koperations" \
  --mc-lifter-probe "$raw/mc-form-probe"
table="$raw/ready-koperations/lowering-table.tsv"
if [ -f "$raw/coverage.tsv" ]; then
  driver_revision=$(cat "$raw/driver-revision.txt")
  revision=$(python3 - "$raw/inputs.json" <<'PY'
import json
import sys
print(json.load(open(sys.argv[1]))["revision"])
PY
  )
  root_revision=$(python3 - "$raw/inputs.json" <<'PY'
import json
import sys
print(json.load(open(sys.argv[1]))["checked_output_root_revision"] or "")
PY
  )
  set -- --resume --retry-incomplete
else
  driver_revision=${M2_DRIVER_REVISION:-$(git -C "$root" rev-parse HEAD)}
  printf '%s\n' "$driver_revision" > "$raw/driver-revision.txt"
  revision=${M2_PASS_REVISION:-$(git -C "$root" rev-parse HEAD)}
  root_revision=${M2_ROOT_REVISION:-$(git -C "$root" rev-parse HEAD)}
  set --
fi
if [ -n "${M2_KOP_IDS:-}" ]; then
  set -- "$@" --kop-ids "$M2_KOP_IDS"
fi
if [ -n "${M2_ABI_REVISION:-}" ]; then
  set -- "$@" --abi-revision "$M2_ABI_REVISION"
fi
if [ "${M2_SECTION_CONVENTIONS:-0}" = 1 ]; then
  set -- "$@" --section-conventions
fi
if [ -n "${M2_SECTION_PLUGIN:-}" ]; then
  set -- "$@" --section-plugin "$M2_SECTION_PLUGIN"
fi
if [ -n "${M2_SECTION_FEATURES:-}" ]; then
  set -- "$@" --section-features "$M2_SECTION_FEATURES"
fi
if [ -n "$root_revision" ]; then
  set -- "$@" --checked-output-root-revision "$root_revision"
fi
run_set() {
  run_output=$1
  run_names=$2
  shift 2
  set -- \
    --ir "$ir" --image "$image" --bound-pairs "$pairs" \
    --p-table "$table" --link-unit vmlinux --out "$run_output" \
    --function-file "$run_names" --pass-revision "$revision" \
    --normalize-btf-lines --prune-dead-data \
    --pack-defined-abi --pack-defined-return --machine-imports \
    --constant-callbacks --checked-output-root 4096 \
    --checked-root-mode all-bounded --checked-root-entries 16 \
    --entry-pointer-fields --entry-pointer-graph --entry-graph-arguments \
    --entry-inline-target --entry-context \
    --no-lower-cttz --no-lower-dynamic-memset \
    --preflight --workers 2 --guest-batch 100 --chunk 100 "$@"
  if [ -n "${M2_LIBBPF_STATIC:-}" ]; then
    set -- "$@" --compile-only
  fi
  if [ "${M2_CUT_NATIVE_CALLEES:-0}" = 1 ]; then
    : "${M2_NATIVE_ADDRESSES:?M2_NATIVE_ADDRESSES is required with M2_CUT_NATIVE_CALLEES}"
    set -- "$@" --native-addresses "$M2_NATIVE_ADDRESSES" --cut-native-callees
    if [ -n "${M2_PROVIDER_COVERAGE:-}" ]; then
      set -- "$@" --provider-coverage "$M2_PROVIDER_COVERAGE"
    fi
    if [ -n "${M2_PROVIDER_TARGETS:-}" ]; then
      set -- "$@" --provider-targets "$M2_PROVIDER_TARGETS"
    fi
    if [ -n "${M2_TYPED_DISPATCH_PLUGIN:-}" ]; then
      set -- "$@" --indirect-plugin "$M2_TYPED_DISPATCH_PLUGIN"
    fi
    python3 "$root/experiments/m2-busybox-set/run-committed-driver.py" \
      "$driver_revision" "$@"
  elif [ -n "${M2_TYPED_DISPATCH_PLUGIN:-}" ]; then
    : "${M2_NATIVE_ADDRESSES:?M2_NATIVE_ADDRESSES is required with M2_TYPED_DISPATCH_PLUGIN}"
    python3 "$root/tools/componentizer/indirect/run.py" \
      --plugin "$M2_TYPED_DISPATCH_PLUGIN" \
      --native-addresses "$M2_NATIVE_ADDRESSES" \
      --driver-revision "$driver_revision" --canonical -- "$@"
  else
    python3 "$root/experiments/m2-busybox-set/run-committed-driver.py" \
      "$driver_revision" "$@"
  fi
  if [ -n "${M2_LIBBPF_STATIC:-}" ]; then
    python3 "$root/experiments/m2-busybox-set/load-frozen.py" \
      --run "$run_output" --revision "$driver_revision" \
      --libbpf "$M2_LIBBPF_STATIC"
  fi
}
run_set "$raw" "$raw/functions.txt" "$@"

python3 "$root/tools/componentizer/whole_kernel/select_btf_retry.py" \
  list "$raw" "$raw/btf-functions.txt"
current=$raw
if [ -s "$raw/btf-functions.txt" ]; then
  run_set "$raw/btf-retry" "$raw/btf-functions.txt" --prune-dead-entry "$@"
  python3 "$root/tools/componentizer/whole_kernel/select_btf_retry.py" \
    select "$raw" "$raw/btf-retry" "$raw/btf-merged"
  current=$raw/btf-merged
fi
if [ -n "${M2_ABI_RETRY_REVISION:-}" ]; then
  python3 "$root/experiments/m2-busybox-set/select-abi-memory.py" \
    list "$current" "$raw/abi-memory-functions.txt"
  if [ -s "$raw/abi-memory-functions.txt" ]; then
    run_set "$raw/abi-memory-retry" "$raw/abi-memory-functions.txt" \
      "$@" --abi-revision "$M2_ABI_RETRY_REVISION"
    python3 "$root/experiments/m2-busybox-set/select-abi-memory.py" \
      select "$current" "$raw/abi-memory-retry" "$raw/abi-memory-merged"
    current=$raw/abi-memory-merged
  fi
fi
if [ -n "${M2_ROOT_RETRY_REVISION:-}" ]; then
  python3 "$root/experiments/m2-busybox-set/select-root-retry.py" \
    list "$current" "$raw/root-retry-functions.txt"
  if [ -s "$raw/root-retry-functions.txt" ]; then
    run_set "$raw/root-retry" "$raw/root-retry-functions.txt" \
      "$@" --checked-output-root-revision "$M2_ROOT_RETRY_REVISION"
    python3 "$root/experiments/m2-busybox-set/select-root-retry.py" \
      select "$current" "$raw/root-retry" "$raw/root-retry-merged"
    current=$raw/root-retry-merged
  fi
fi
python3 "$root/experiments/m2-busybox-set/audit-source-bodies.py" \
  --coverage "$current/coverage.tsv" --output "$raw/source-bodies.tsv"
