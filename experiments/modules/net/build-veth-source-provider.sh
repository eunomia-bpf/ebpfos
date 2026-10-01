#!/bin/sh
# SPDX-License-Identifier: MIT
# Extract unchanged veth callbacks; lower foreign handles to typed effects.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
OUT=${1:?output directory required}
mkdir -p "$OUT"
OUT=$(CDPATH='' cd -- "$OUT" && pwd)
python3 "$ROOT/experiments/modules/net/compile.py" veth --opt 0 \
    --out "$OUT/source" > "$OUT/front-end.log"
clang++ -fPIC -shared "$ROOT/tools/componentizer/net_effect_pass.cpp" \
    -o "$OUT/net_effect_pass.so" \
    $(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs
EBPFOS_NET_ENTRIES=veth_get_iflink opt \
    -load-pass-plugin="$OUT/net_effect_pass.so" \
    -passes='ebpfos-net-effects,verify' -S \
    "$OUT/source/veth.ll" -o "$OUT/effects.ll"
llvm-extract -func=veth_get_iflink -S "$OUT/effects.ll" \
    -o "$OUT/iflink-only.ll"
llvm-extract -func=veth_xmit -S "$OUT/source/veth.ll" \
    -o "$OUT/xmit-only.ll"
clang++ -fPIC -shared "$ROOT/tools/componentizer/foreign_handle_pass.cpp" \
    -o "$OUT/foreign_handle_pass.so" \
    $(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs
EBPFOS_FOREIGN_CONTRACT="$ROOT/experiments/modules/net/veth-foreign-handles.tsv" opt \
    -load-pass-plugin="$OUT/foreign_handle_pass.so" \
    -passes='ebpfos-foreign-handles,verify' -S \
    "$OUT/xmit-only.ll" -o "$OUT/xmit-handles.ll" \
    2> "$OUT/foreign-lowering.log"
EBPFOS_NET_ENTRIES=veth_xmit opt \
    -load-pass-plugin="$OUT/net_effect_pass.so" \
    -passes='ebpfos-net-effects,verify' -S \
    "$OUT/xmit-handles.ll" -o "$OUT/xmit-effects.ll"
clang -target bpf -O2 -g -emit-llvm -c -DM2_VETH_SOURCE \
    -DM2_VETH_SOURCE_XMIT \
    "$ROOT/experiments/modules/net/veth-provider.bpf.c" \
    -o "$OUT/wrapper.bc"
llvm-link "$OUT/iflink-only.ll" "$OUT/xmit-effects.ll" \
    "$OUT/wrapper.bc" -o "$OUT/linked.bc"
opt -passes='default<O2>,verify' "$OUT/linked.bc" -o "$OUT/optimized.bc"
llc -march=bpf -filetype=obj "$OUT/optimized.bc" \
    -o "$OUT/veth-provider.bpf.o"
llvm-objdump -dr "$OUT/veth-provider.bpf.o" > "$OUT/disassembly.txt"
llvm-nm -u "$OUT/veth-provider.bpf.o" > "$OUT/imports.txt"
printf 'M2_VETH_SOURCE_OBJECT=%s\n' "$OUT/veth-provider.bpf.o"
