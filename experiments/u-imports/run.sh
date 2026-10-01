#!/bin/sh
# SPDX-License-Identifier: GPL-2.0
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
out=$(mkdir -p "${1:?results directory required}" && CDPATH='' cd -- "$1" && pwd)
vmlinux=${2:-$root/.build/kernel-x86_64/vmlinux}

for unit in eventfd pipe brd; do
  python3 "$root/tools/componentizer/arch/ebpf/compile.py" \
    --source "$root/kernel" --unit "$unit" --out "$out/$unit" --object \
    > "$out/$unit-driver.log" 2>&1
done
sh "$root/experiments/modules/net/build-abi-pass.sh" "$out/arena_abi.so"
python3 "$root/tools/componentizer/arch/ebpf/compile-source.py" \
  drivers/net/dummy.c --module-name dummy --out "$out/dummy" --object \
  --arena-abi "$out/arena_abi.so" \
  > "$out/dummy-driver.log" 2>&1
sh "$root/tools/componentizer/imports/build.sh" "$out/generate"
"$out/generate" "$vmlinux" "$out/bindings.tsv" "$out/candidates.c" \
  eventfd "$out/eventfd/eventfd.o" pipe "$out/pipe/pipe.o" \
  brd "$out/brd/brd.o" dummy "$out/dummy/source.o"
python3 "$root/experiments/u-imports/discover.py" \
  --inventory "$out/bindings.tsv" --out "$out/semantics" \
  > "$out/discover.log"
sh "$root/tools/componentizer/imports/build-bind.sh" "$out/bind"
"$out/bind" "$vmlinux" "$out/bindings.tsv" \
  "$out/semantics/semantics.tsv" "$out/imports-generated.c" \
  "$out/pairs.tsv" "$out/lock-pairs.tsv"
sh "$root/tools/componentizer/imports/build-sleep.sh" "$out/sleep"
llvm-objdump -d --no-show-raw-insn "$vmlinux" | \
  "$out/sleep" "$out/bindings.tsv" > "$out/sleep.tsv"
clang --version > "$out/compiler.txt"
sha256sum "$vmlinux" > "$out/vmlinux.sha256"
printf 'Import inventory: %s\n' "$out/bindings.tsv"
printf 'Bound wrappers: %s\n' "$out/imports-generated.c"
