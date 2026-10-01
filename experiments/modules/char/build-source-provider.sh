#!/bin/sh
# SPDX-License-Identifier: MIT
# Build a diagnostic provider from selected unchanged mem.c source methods.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
OUT=${1:?output directory required}
mkdir -p "$OUT"
OUT=$(CDPATH='' cd -- "$OUT" && pwd)
python3 "$ROOT/tools/componentizer/arch/ebpf/compile-source.py" \
    drivers/char/mem.c --opt 0 --out "$OUT/source" > "$OUT/front-end.log"
clang++ -fPIC -shared "$ROOT/tools/componentizer/iter_effect_pass.cpp" \
    -o "$OUT/iter_effect_pass.so" \
    $(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs
EBPFOS_EFFECT_ENTRIES=read_iter_null,read_null,write_null,write_full,null_lseek,read_zero,read_iter_zero,write_iter_null \
    opt -load-pass-plugin="$OUT/iter_effect_pass.so" \
    -passes='ebpfos-iterator-effects,verify' -S \
    "$OUT/source/source.ll" -o "$OUT/effects.ll" \
    2> "$OUT/effects.log"
llvm-extract -func=read_iter_null -func=read_null -func=write_null \
    -func=write_full -func=null_lseek -func=read_zero \
    -func=read_iter_zero -func=write_iter_null -S \
    "$OUT/effects.ll" -o "$OUT/methods.ll"
clang -target bpf -O2 -g -emit-llvm -c \
    "$ROOT/experiments/modules/char/provider-wrapper.c" \
    -o "$OUT/wrapper.bc"
llvm-link "$OUT/methods.ll" "$OUT/wrapper.bc" -o "$OUT/linked.bc"
opt -passes='default<O2>,verify' "$OUT/linked.bc" -o "$OUT/optimized.bc"
llc -march=bpf -filetype=obj "$OUT/optimized.bc" \
    -o "$OUT/char-provider.bpf.o"
llvm-objdump -dr "$OUT/char-provider.bpf.o" > "$OUT/disassembly.txt"
printf 'M3_SOURCE_OBJECT=%s\n' "$OUT/char-provider.bpf.o"
