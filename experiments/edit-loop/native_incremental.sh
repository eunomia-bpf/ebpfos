#!/bin/sh
# Measure the Native step of the edit loop (docs/design/engineering.md, "Three
# minutes from edit to boot"): a cold Kbuild in a fixed tree, then the same tree
# after one kernel .c file changes, then after it changes back.
# usage: native_incremental.sh KERNEL_SOURCE CONFIG PAHOLE TREE JOBS OUT
set -eu
source=$1 config=$2 pahole=$3 tree=$4 jobs=$5 out=$6
root=$(cd "$(dirname "$0")/../.." && pwd)
mkdir -p "$tree/kernel" "$out"
# Unchanged files keep their times, so Kbuild rebuilds only what changed.
rsync -rlc --delete --exclude=.git "$source/" "$tree/kernel/"
build() {
  start=$(date +%s)
  python3 -m tools.aot.build --kernel-source "$tree/kernel" --work "$tree/build" \
    --inputs "$tree/inputs" --config "$config" --native-ir "$tree/inputs/linked-ir.bc" \
    --pahole "$pahole" --native-only --jobs "$jobs" > "$out/$1.log" 2>&1
  echo "$1 $(( $(date +%s) - start ))" >> "$out/times.txt"
}
cd "$root"
: > "$out/times.txt"
build cold
build unchanged
file=kernel/bpf/btf.c
cp "$tree/kernel/$file" "$out/btf.c.orig"
printf '\n/* edit-loop measurement */\nint ebpfos_edit_loop_marker;\n' >> "$tree/kernel/$file"
build one-file-changed
cp "$out/btf.c.orig" "$tree/kernel/$file"
build one-file-restored
cat "$out/times.txt"
