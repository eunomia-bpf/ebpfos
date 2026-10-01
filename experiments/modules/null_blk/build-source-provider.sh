#!/bin/sh
# SPDX-License-Identifier: MIT
# Compile unchanged null_blk/main.c and specialize its no-storage request path.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
OUT=${1:?output directory required}
mkdir -p "$OUT"
OUT=$(CDPATH='' cd -- "$OUT" && pwd)
python3 "$ROOT/tools/componentizer/arch/ebpf/compile-source.py" \
    drivers/block/null_blk/main.c --opt 0 --module-name null_blk \
    --out "$OUT/source" > "$OUT/front-end.log"
clang++ -fPIC -shared "$ROOT/tools/componentizer/iter_effect_pass.cpp" \
    -o "$OUT/iter_effect_pass.so" \
    $(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs
EBPFOS_EFFECT_ENTRIES=null_process_cmd \
    opt -load-pass-plugin="$OUT/iter_effect_pass.so" \
    -passes='ebpfos-iterator-effects,verify' -S \
    "$OUT/source/source.ll" -o "$OUT/effects.ll" \
    2> "$OUT/effects.log"
llvm-extract -func=null_process_cmd -S "$OUT/effects.ll" \
    -o "$OUT/method.ll"
clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ \
    -std=gnu11 -fms-extensions -fno-strict-aliasing \
    -DMODULE '-DKBUILD_MODNAME="null_blk"' \
    -I"$ROOT/tools/componentizer/arch/ebpf/include" \
    -I"$OUT/source/arch/overlay" -I"$ROOT/kernel/include" \
    -I"$ROOT/kernel/include/uapi" \
    -I"$ROOT/kernel/drivers/block/null_blk" \
    -include "$ROOT/kernel/include/linux/compiler-version.h" \
    -include "$ROOT/kernel/include/linux/kconfig.h" \
    -emit-llvm -c "$ROOT/experiments/modules/null_blk/provider-wrapper.c" \
    -o "$OUT/wrapper.bc" > "$OUT/wrapper.log" 2>&1
llvm-link "$OUT/method.ll" "$OUT/wrapper.bc" -o "$OUT/linked.bc"
opt -passes='default<O2>,verify' "$OUT/linked.bc" -o "$OUT/optimized.bc"
llvm-extract -func=null_source_provider -glob=LICENSE "$OUT/optimized.bc" \
    -o "$OUT/entry.bc"
llc -march=bpf -filetype=obj "$OUT/entry.bc" \
    -o "$OUT/null-provider.bpf.o"
llvm-objdump -dr "$OUT/null-provider.bpf.o" > "$OUT/disassembly.txt"
printf 'M3_NULL_SOURCE_OBJECT=%s\n' "$OUT/null-provider.bpf.o"
