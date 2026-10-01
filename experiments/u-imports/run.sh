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
python3 "$root/tools/componentizer/arch/ebpf/compile-source.py" \
  drivers/net/dummy.c --module-name dummy --out "$out/dummy" \
  > "$out/dummy-driver.log" 2>&1
llvm-as "$out/dummy/source.ll" -o "$out/dummy/source.bc"
llvm-nm -u "$out/dummy/source.bc" | awk '{print $NF}' | sort -u > "$out/dummy.imports"
sh "$root/tools/componentizer/imports/build.sh" "$out/generate"
"$out/generate" "$vmlinux" "$out/bindings.tsv" "$out/candidates.c" \
  eventfd "$out/eventfd/eventfd.o" pipe "$out/pipe/pipe.o" \
  brd "$out/brd/brd.o" dummy "$out/dummy.imports"
clang --version > "$out/compiler.txt"
sha256sum "$vmlinux" > "$out/vmlinux.sha256"
printf 'Import inventory: %s\n' "$out/bindings.tsv"
