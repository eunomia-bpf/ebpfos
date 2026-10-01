#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
clang_build=${1:?Clang Kbuild output required}
result=$(realpath -m "${2:?result directory required}")
mkdir -p "$result"
sh "$root/experiments/kfifo-source-closure/run.sh" "$clang_build" \
	"$result/compiler" > "$result/compiler-summary.txt"
input="$result/compiler/__kfifo_init/lowered.ll"
python3 "$root/experiments/kfifo-bsr-lowering/lower_bsr.py" \
	"$input" "$result/ctlz.ll"
diff -u "$input" "$result/ctlz.ll" > "$result/ir.diff" || true
llvm-as-18 "$result/ctlz.ll" -o "$result/ctlz.bc"
ulimit -c 0
set +e
llc-18 -march=bpf -filetype=obj "$input" -o "$result/original.bpf.o" \
	> "$result/original-codegen.log" 2>&1
original_status=$?
llc-18 -march=bpf -filetype=obj "$result/ctlz.ll" \
	-o "$result/ctlz.bpf.o" > "$result/ctlz-codegen.log" 2>&1
ctlz_status=$?
llc-19 -march=bpf -filetype=obj "$input" \
	-o "$result/original-llvm19.bpf.o" \
	> "$result/original-llvm19-codegen.log" 2>&1
original_llvm19_status=$?
llc-19 -march=bpf -filetype=obj "$result/ctlz.ll" \
	-o "$result/ctlz-llvm19.bpf.o" \
	> "$result/ctlz-llvm19-codegen.log" 2>&1
ctlz_llvm19_status=$?
set -e
{
	clang-18 --version | head -1
	llc-18 --version | head -1
	llc-19 --version | head -1
	llvm-as-18 --version | head -1
} > "$result/tools.txt"
sha256sum "$input" "$result/ctlz.ll" "$result/ctlz.bc" \
	> "$result/identity.txt"
sha256sum "$result/ctlz-llvm19.bpf.o" >> "$result/identity.txt"
printf 'llvm18_original_status=%s\nllvm18_ctlz_status=%s\nllvm19_original_status=%s\nllvm19_ctlz_status=%s\n' \
	"$original_status" "$ctlz_status" \
	"$original_llvm19_status" "$ctlz_llvm19_status" | tee "$result/summary.txt"
test "$original_status" -ne 0
test "$ctlz_status" -ne 0
test "$original_llvm19_status" -ne 0
test "$ctlz_llvm19_status" -eq 0
test -s "$result/ctlz-llvm19.bpf.o"
