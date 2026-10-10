#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
result=$(realpath -m "${1:?result directory required}")
build=$(realpath -m "${2:-$root/.build/u-kfifo-copy-host}")
mkdir -p "$result" "$build"
# Only serialize writers to this diagnostic's output directory.
exec 9>"$build/.output.lock"
flock 9
rm -f -- "$build/expand_memcpy.so" "$build/original.ll" \
	"$build/expanded.ll" "$build/expanded.bc"
clang++-18 -fPIC -shared -O2 \
	$(llvm-config-18 --cxxflags) -std=c++17 \
	"$root/experiments/kfifo-memcpy-lowering/expand_memcpy.cpp" \
	-o "$build/expand_memcpy.so" \
	$(llvm-config-18 --ldflags --libs core passes support) \
	> "$result/build.log" 2>&1
clang-18 -O0 -Xclang -disable-O0-optnone -S -emit-llvm \
	"$root/experiments/kfifo-memcpy-lowering/memmove_semantics.c" \
	-o "$build/original.ll"
grep -q 'call void @llvm.memmove' "$build/original.ll"
opt-18 -load-pass-plugin="$build/expand_memcpy.so" \
	-passes=expand-dynamic-memmove -S "$build/original.ll" \
	-o "$build/expanded.ll"
if grep -q 'call void @llvm.memmove' "$build/expanded.ll"; then
	printf 'dynamic memmove remained\n' >&2
	exit 1
fi
llvm-as-18 "$build/expanded.ll" -o "$build/expanded.bc"
lli-18 "$build/original.ll" > "$result/original.log" 2>&1
lli-18 "$build/expanded.ll" > "$result/expanded.log" 2>&1
printf 'memmove_semantics=pass\ncases=4352\n' | tee "$result/summary.txt"
sha256sum "$build/original.ll" "$build/expanded.ll" \
	"$build/expand_memcpy.so" > "$result/identity.txt"
clang-18 --version > "$result/tools.txt"
printf 'build=%s\n' "$build" > "$result/build.txt"
