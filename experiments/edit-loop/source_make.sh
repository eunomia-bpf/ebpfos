#!/bin/sh
# Measure the make-driven Source step in a persistent tree: tools, extraction,
# a sample of units, then the same make again with nothing changed.
# usage: source_make.sh TREE SAMPLE OUT
set -eu
tree=$1 sample=$2 out=$3
root=$(cd "$(dirname "$0")/../.." && pwd)
mkdir -p "$out"
cd "$root"
: > "$out/times.txt"
step() {
  name=$1; shift
  start=$(date +%s)
  "$@" > "$out/$name.log" 2>&1
  echo "$name $(( $(date +%s) - start ))" >> "$out/times.txt"
}
step tools make -f tools/aot/units.mk T="$tree" tools
step extract make -f tools/aot/units.mk T="$tree" extract
step extract-again make -f tools/aot/units.mk T="$tree" extract
targets=$(ls "$tree/src" | grep '\.bc$' | head -n "$sample" | sed "s#\(.*\)\.bc#$tree/units/\1/result.json#")
step sample make -f tools/aot/units.mk T="$tree" -j16 $targets
step sample-again make -f tools/aot/units.mk T="$tree" -j16 $targets
ls "$tree/src" | grep -c '\.bc$' > "$out/units.txt"
cat "$out/times.txt"
