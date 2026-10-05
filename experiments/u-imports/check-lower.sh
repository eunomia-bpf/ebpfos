#!/bin/sh
# SPDX-License-Identifier: GPL-2.0
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
out=$(mkdir -p "${1:?results directory required}" && CDPATH='' cd -- "$1" && pwd)
pairs=${2:?generated pairs.tsv required}
sh "$root/tools/componentizer/imports/build-lower.sh" "$out/lower.so"
sh "$root/experiments/f-per-function/build.sh" "$out/unit.so"
U_BOUND_PAIRS=$(realpath "$pairs") \
  python3 "$root/tools/componentizer/arch/ebpf/compile.py" \
  --source "$root/kernel" --unit eventfd --out "$out/eventfd" \
  --plugin "$out/lower.so" --plugin "$out/unit.so" \
  --f-mode closure --f-function eventfd_fget \
  --f-entry-section syscall --object > "$out/compile-driver.log"
obj="$out/eventfd/eventfd.o"
llvm-nm -u "$obj" > "$out/undefined.txt"
"$root/kernel/tools/bpf/bpftool/bpftool" btf dump file "$obj" format raw \
  > "$out/object-btf.txt"
grep -q ' U bpf_ebpfos_import_fget$' "$out/undefined.txt"
grep -q "FUNC 'bpf_ebpfos_import_fget'" "$out/object-btf.txt"
if grep -q "FUNC 'fget' .*linkage=extern" "$out/object-btf.txt"; then
  echo 'stale fget BTF declaration' >&2
  exit 1
fi
printf 'BTF_IMPORT_RENAME_PASS\n'
