#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
out=${1:?output directory required}
mkdir -p "$out"
out=$(CDPATH='' cd -- "$out" && pwd)
clang++ -fPIC -shared "$root/tools/componentizer/arena_abi_pass.cpp" \
    -o "$out/abi.so" $(llvm-config --cxxflags --ldflags --libs core passes) \
    -Wl,-z,defs
clang -O0 -Xclang -disable-O0-optnone -emit-llvm -c \
    "$root/experiments/m3-busybox-set/wide-mul-input.c" -o "$out/input.bc"
opt -load-pass-plugin="$out/abi.so" \
    -passes='ebpfos-lower-wide-mul-compare,verify' \
    "$out/input.bc" -o "$out/lowered.bc" 2> "$out/pass.log"
test "$(grep -c 'EBPFOS_WIDE_MUL_COMPARE lowered=4' "$out/pass.log")" = 1
clang -O2 -c "$out/lowered.bc" -o "$out/lowered.o"
clang -O2 -Wall -Wextra -Werror \
    "$root/experiments/m3-busybox-set/wide-mul-test.c" \
    "$out/lowered.o" -o "$out/test"
"$out/test" | tee "$out/result.log"
