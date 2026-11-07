#!/bin/sh
# Load one A batch of the persistent tree twice, with one loader and with one
# loader per CPU, to separate a per-object fault from one that needs
# concurrent loads (experiments/edit-loop, tree A run of 2026-11-07).
# usage: batch_loads.sh TREE BATCH OUT
set -u
tree=$1 batch=$2 out=$3
in=$tree/inputs
root=$(cd "$(dirname "$0")/../.." && pwd)
cd "$root"
mkdir -p "$out"
for jobs in 1 0; do
  run=$out/jobs-$jobs
  start=$(date +%s)
  python3 -m tools.aot.export --files "$in/export/$batch/files.json" \
    --driver "$in/exporter/image_export" --kernel-image "$in/native.bzImage" \
    --run "$run" --output "$run/objects-out" --native "$in/native.o" \
    --objtool "$tree/build/tools/objtool/objtool" --config "$tree/kernel.config" \
    --source-config "$tree/kernel.config" --memory-mib 4096 --timeout-seconds 600 \
    --load-jobs "$jobs" --constant-pools "$in/export/$batch/pools.json" > "$run.log" 2>&1
  rc=$?
  oops=$(zcat "$run/run-serial.log.gz" 2>/dev/null | grep -c "BUG: kernel NULL pointer")
  echo "load-jobs=$jobs rc=$rc oops=$oops seconds=$(( $(date +%s) - start ))" >> "$out/summary.txt"
done
cat "$out/summary.txt"
