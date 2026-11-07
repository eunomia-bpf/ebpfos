#!/bin/sh
# Run tree targets in order and time each one (docs/design/engineering.md,
# "Three minutes from edit to boot"). Stops at the first failing target.
# usage: tree_steps.sh TREE OUT TARGET...
set -u
tree=$1 out=$2
shift 2
root=$(cd "$(dirname "$0")/../.." && pwd)
cd "$root"
mkdir -p "$out"
for target in "$@"; do
  start=$(date +%s)
  make -f tools/aot/tree.mk T="$tree" "$target" > "$out/$target.log" 2>&1
  rc=$?
  echo "$target rc=$rc seconds=$(( $(date +%s) - start ))" | tee -a "$out/times.txt"
  [ $rc -eq 0 ] || exit $rc
done
