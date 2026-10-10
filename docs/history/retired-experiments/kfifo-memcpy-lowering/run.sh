#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
clang_build=${1:?Clang Kbuild output required}
result=$(realpath -m "${2:?result directory required}")
copy_pass=${3:-expand-dynamic-memcpy}
case "$copy_pass" in
	expand-dynamic-memcpy|expand-dynamic-memcpy-decrement) ;;
	*) printf 'unsupported memcpy pass: %s\n' "$copy_pass" >&2; exit 2 ;;
esac
mkdir -p "$result"
: > "$result/summary.txt"
clang++-19 -std=c++17 -fPIC -shared -O2 \
	$(llvm-config-19 --cxxflags) \
	"$root/experiments/kfifo-memcpy-lowering/expand_memcpy.cpp" \
	-o "$result/expand_memcpy.so" \
	$(llvm-config-19 --ldflags --libs core passes support)
sh "$root/experiments/kfifo-source-closure/run.sh" "$clang_build" \
	"$result/compiler" > "$result/compiler-summary.txt"
ulimit -c 0
for method in __kfifo_in __kfifo_out; do
	input="$result/compiler/$method/lowered.ll"
	set +e
	llc-19 -march=bpf -filetype=obj "$input" \
		-o "$result/$method.original.o" \
		> "$result/$method.original.log" 2>&1
	original_status=$?
	set -e
	opt-19 -load-pass-plugin="$result/expand_memcpy.so" \
		-passes="$copy_pass" -S "$input" \
		-o "$result/$method.expanded.ll"
	llvm-as-19 "$result/$method.expanded.ll" \
		-o "$result/$method.expanded.bc"
	set +e
	llc-19 -march=bpf -filetype=obj "$result/$method.expanded.ll" \
		-o "$result/$method.expanded.o" \
		> "$result/$method.expanded.log" 2>&1
	expanded_status=$?
	set -e
	printf '%s original=%s expanded=%s\n' "$method" \
		"$original_status" "$expanded_status" | tee -a "$result/summary.txt"
	test "$original_status" -ne 0
	test "$expanded_status" -eq 0
	test -s "$result/$method.expanded.o"
done
printf 'copy_pass=%s\n' "$copy_pass" >> "$result/summary.txt"
{
	clang++-19 --version | head -1
	opt-19 --version | head -1
	llc-19 --version | head -1
} > "$result/tools.txt"
sha256sum "$result/expand_memcpy.so" \
	"$result/__kfifo_in.expanded.o" \
	"$result/__kfifo_out.expanded.o" > "$result/identity.txt"
