#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
if [ "$#" -ne 2 ]; then
  echo "usage: $0 CANONICAL_CENSUS_DIR RAW_OUT" >&2
  exit 2
fi
census=$1
raw=$2
mkdir -p "$raw"
python3 - "$census/inputs.json" "$root/experiments/m2-busybox-set/canonical.py" <<'PY'
import json
import subprocess
import sys

inputs = json.load(open(sys.argv[1]))
subprocess.run(["python3", sys.argv[2], "--ir", inputs["ir"],
                "--image", inputs["image"]], check=True)
PY
python3 "$root/experiments/m2-busybox-set/frontier.py" \
  --executed "$root/experiments/m2-busybox-set/canonical-executed.tsv" \
  --census "$census" \
  --strict-table "$census/machine-table.tsv" --same-image \
  --out "$raw" \
  --report "$raw/frontier.md"
