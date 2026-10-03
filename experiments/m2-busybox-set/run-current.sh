#!/bin/sh
set -eu

if [ "$#" -lt 5 ] || [ "$#" -gt 6 ]; then
  echo "usage: $0 LINKED_IR BZIMAGE BOUND_PAIRS KOP_TABLE RAW_OUT [EXECUTED_TSV]" >&2
  exit 2
fi
root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
ir=$1
image=$2
pairs=$3
table=$4
raw=$5
executed=${6:-"$root/results/m2-busybox-set-20261001/executed-functions.tsv"}
mkdir -p "$raw"
python3 "$root/experiments/m2-busybox-set/apply-lowerings.py" \
  --table "$table" \
  --rules "$root/experiments/m2-busybox-set/effect-lowerings.json" \
  --output "$raw/p-table.tsv"
python3 "$root/tools/componentizer/plan/koperation_generate.py" \
  --table "$raw/p-table.tsv" --out "$raw/ready-koperations"
table="$raw/ready-koperations/lowering-table.tsv"
python3 - "$executed" \
  "$raw/functions.txt" <<'PY'
import csv
import sys

with open(sys.argv[1]) as stream:
    names = sorted(row["function"] for row in csv.DictReader(stream, delimiter="\t")
                   if row["join"] == "exact")
if len(names) != len(set(names)):
    raise SystemExit("duplicate exact trace symbols")
with open(sys.argv[2], "w") as stream:
    stream.write("\n".join(names) + "\n")
print(f"selected={len(names)}")
PY
if [ -f "$raw/coverage.tsv" ]; then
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
if [ -n "$root_revision" ]; then
  set -- "$@" --checked-output-root-revision "$root_revision"
fi
run_set() {
  run_output=$1
  run_names=$2
  shift 2
  python3 "$root/tools/componentizer/whole_kernel/run.py" \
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
  fi
fi
