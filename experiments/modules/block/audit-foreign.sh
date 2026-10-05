#!/bin/sh
# SPDX-License-Identifier: MIT
# Compile unchanged brd and enumerate foreign crossings needing import rules.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
out=${1:?untracked output directory required}
mkdir -p "$out"
out=$(CDPATH='' cd -- "$out" && pwd)
python3 "$root/tools/componentizer/arch/ebpf/compile-source.py" \
  drivers/block/brd.c --module-name brd --config BLK_DEV_RAM --opt 0 \
  --out "$out/source" > "$out/front-end.log"
clang++ -fPIC -shared "$root/tools/componentizer/foreign_handle_pass.cpp" \
  -o "$out/foreign.so" \
  $(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs
ulimit -c 0
set +e
EBPFOS_FOREIGN_CONTRACT="$root/experiments/modules/block/foreign-contract.tsv" \
  opt -load-pass-plugin="$out/foreign.so" \
  -passes='ebpfos-foreign-handles,verify' -S \
  "$out/source/source.ll" -o "$out/brd-lowered.ll" \
  > "$out/lowering.log" 2>&1
rc=$?
set -e
grep '^foreign-handles: unmapped' "$out/lowering.log" \
  > "$out/unmapped.txt" || true
printf 'brd_foreign_audit front_end=0 lowering=%s unresolved_kinds=%s raw=%s\n' \
  "$rc" "$(wc -l < "$out/unmapped.txt")" "$out"
