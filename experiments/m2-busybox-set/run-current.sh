#!/bin/sh
set -eu

if [ "$#" -ne 5 ]; then
  echo "usage: $0 LINKED_IR BZIMAGE BOUND_PAIRS KOP_TABLE RAW_OUT" >&2
  exit 2
fi
root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
ir=$1
image=$2
pairs=$3
table=$4
raw=$5
mkdir -p "$raw"
python3 - "$root/results/m2-busybox-set-20261001/executed-functions.tsv" \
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
  set -- --resume --retry-incomplete
else
  revision=$(git -C "$root" rev-parse HEAD)
  set --
fi
python3 "$root/tools/componentizer/whole_kernel/run.py" \
  --ir "$ir" --image "$image" --bound-pairs "$pairs" \
  --p-table "$table" --link-unit vmlinux --out "$raw" \
  --function-file "$raw/functions.txt" --pass-revision "$revision" \
  --preflight --workers 2 --guest-batch 100 --chunk 100 "$@"
