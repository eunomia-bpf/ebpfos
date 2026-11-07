#!/bin/sh
# Time one kernel edit through a persistent tree, step by step, then the
# revert back to the checkout (docs/design/engineering.md, "Three minutes from
# edit to boot"). The edit is made in the tree's own kernel copy; sync
# restores the checkout's file afterwards.
# usage: edit_loop.sh TREE FILE SED_EXPRESSION OUT
set -u
tree=$1 file=$2 expression=$3 out=$4
root=$(cd "$(dirname "$0")/../.." && pwd)
cd "$root"
mkdir -p "$out"
step() {
  start=$(date +%s)
  make -f tools/aot/tree.mk T="$tree" "$1" > "$out/$2-$1.log" 2>&1
  rc=$?
  echo "$2 $1 rc=$rc seconds=$(( $(date +%s) - start ))" >> "$out/times.txt"
}
sed -i "$expression" "$tree/kernel/$file"
for target in native units export boot; do step $target edit; done
step sync revert
for target in native units export boot; do step $target revert; done
cat "$out/times.txt"
