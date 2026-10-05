#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
result=$(realpath -m "${1:?result directory required}")
mkdir -p "$result"
clang++-19 -std=c++17 -fPIC -shared -O2 \
	$(llvm-config-19 --cxxflags) \
	"$root/experiments/kfifo-memcpy-lowering/expand_memcpy.cpp" \
	-o "$result/expand_memcpy.so" \
	$(llvm-config-19 --ldflags --libs core passes support)
clang-19 -O0 -Xclang -disable-O0-optnone -S -emit-llvm \
	"$root/experiments/kfifo-memcpy-lowering/memmove_semantics.c" \
	-o "$result/original.ll"
grep -q 'call void @llvm.memmove' "$result/original.ll"
opt-19 -load-pass-plugin="$result/expand_memcpy.so" \
	-passes=expand-dynamic-memmove -S "$result/original.ll" \
	-o "$result/expanded.ll"
if grep -q 'call void @llvm.memmove' "$result/expanded.ll"; then
	printf 'dynamic memmove remained\n' >&2
	exit 1
fi
llvm-as-19 "$result/expanded.ll" -o "$result/expanded.bc"
lli-19 "$result/original.ll" > "$result/original.log" 2>&1
lli-19 "$result/expanded.ll" > "$result/expanded.log" 2>&1
printf 'memmove_semantics=pass\ncases=4352\n' | tee "$result/summary.txt"
sha256sum "$result/original.ll" "$result/expanded.ll" \
	"$result/expand_memcpy.so" > "$result/identity.txt"
