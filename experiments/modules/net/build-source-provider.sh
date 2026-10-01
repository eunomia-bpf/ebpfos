#!/bin/sh
# SPDX-License-Identifier: MIT
# Extract an ops method from unchanged dummy.c and lower its API imports.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
OUT=${1:?output directory required}
mkdir -p "$OUT"
OUT=$(CDPATH='' cd -- "$OUT" && pwd)
python3 "$ROOT/experiments/modules/net/compile.py" dummy --opt 0 \
    --out "$OUT/source" > "$OUT/front-end.log"
clang++ -fPIC -shared "$ROOT/tools/componentizer/net_effect_pass.cpp" \
    -o "$OUT/net_effect_pass.so" \
    $(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs
EBPFOS_NET_ENTRIES=dummy_xmit,dummy_get_stats64,dummy_change_carrier,set_multicast_list opt \
    -load-pass-plugin="$OUT/net_effect_pass.so" \
    -passes='ebpfos-net-effects,verify' -S \
    "$OUT/source/dummy.ll" -o "$OUT/effects.ll"
llvm-extract -func=dummy_xmit -func=dummy_get_stats64 \
    -func=dummy_change_carrier -func=set_multicast_list \
    -S "$OUT/effects.ll" \
    -o "$OUT/xmit-only.ll"
clang -target bpf -O2 -g -emit-llvm -c \
    "$ROOT/experiments/modules/net/dummy-source-wrapper.c" \
    -o "$OUT/wrapper.bc"
llvm-link "$OUT/xmit-only.ll" "$OUT/wrapper.bc" -o "$OUT/linked.bc"
opt -passes='default<O2>,verify' "$OUT/linked.bc" -o "$OUT/optimized.bc"
llc -march=bpf -filetype=obj "$OUT/optimized.bc" \
    -o "$OUT/dummy-provider.bpf.o"
llvm-objdump -dr "$OUT/dummy-provider.bpf.o" > "$OUT/disassembly.txt"
printf 'M2_SOURCE_OBJECT=%s\n' "$OUT/dummy-provider.bpf.o"
