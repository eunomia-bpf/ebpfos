#!/bin/sh
# SPDX-License-Identifier: MIT
# Build a diagnostic provider from selected unchanged mem.c source methods.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
OUT=${1:?output directory required}
mkdir -p "$OUT"
OUT=$(CDPATH='' cd -- "$OUT" && pwd)
python3 "$ROOT/tools/componentizer/arch/ebpf/compile-source.py" \
    drivers/char/mem.c --out "$OUT/source" > "$OUT/front-end.log"
llvm-extract -func=read_iter_null -func=read_null -func=write_null \
    -func=write_full -func=null_lseek -S \
    "$OUT/source/source.ll" -o "$OUT/methods.ll"
clang -target bpf -O2 -g -emit-llvm -c \
    "$ROOT/experiments/modules/char/provider-wrapper.c" \
    -o "$OUT/wrapper.bc"
llvm-link "$OUT/methods.ll" "$OUT/wrapper.bc" -o "$OUT/linked.bc"
opt -passes='default<O2>,verify' "$OUT/linked.bc" -o "$OUT/optimized.bc"
llc -march=bpf -filetype=obj "$OUT/optimized.bc" \
    -o "$OUT/char-provider.bpf.o"
llvm-objdump -dr "$OUT/char-provider.bpf.o" > "$OUT/disassembly.txt"
printf 'M3_SOURCE_OBJECT=%s\n' "$OUT/char-provider.bpf.o"
