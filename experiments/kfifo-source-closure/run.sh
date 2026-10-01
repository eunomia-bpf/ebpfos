#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
build=$(realpath "${1:?Clang Kbuild output required}")
result=$(realpath -m "${2:?result directory required}")
mkdir -p "$result"
cd "$root"

frontend="$root/tools/componentizer/package/x86_frontend.py"
pass="$root/tools/componentizer/plan/x86_ir_pass.cpp"
table="$root/experiments/p-planner/x86-asm-table-round7.tsv"
source_ir="$result/sources/lib/kfifo/source.ll"
plugin="$result/x86-ir-pass.so"
saved="$build/lib/.kfifo.o.cmd"
test -f "$saved"
head -1 "$saved" | grep -q 'clang'

sha256sum kernel/lib/kfifo.c "$saved" "$frontend" "$pass" "$table" \
	> "$result/identity.txt"
clang --version | head -1 > "$result/tools.txt"
opt --version | head -1 >> "$result/tools.txt"
llc --version | head -1 >> "$result/tools.txt"
llc-19 --version | head -1 >> "$result/tools.txt"
python3 "$frontend" --source lib/kfifo.c --build "$build" --out "$result" \
	> "$result/frontend.log" 2>&1
test -f "$source_ir"
sha256sum "$source_ir" "$plugin" >> "$result/identity.txt"
printf 'source_ir=PASS\n' > "$result/summary.txt"

for entry in __kfifo_init __kfifo_in __kfifo_out \
	__kfifo_out_linear __kfifo_skip_r __kfifo_len_r; do
	mkdir -p "$result/$entry"
	set +e
	P_X86_ROOTS="$entry" P_X86_TABLE="$table" \
		opt -load-pass-plugin="$plugin" \
		-passes=p-x86-closure,globaldce,p-x86-lower,p-x86-aggregate-imports,globaldce,verify \
		-S "$source_ir" -o "$result/$entry/lowered.ll" \
		> "$result/$entry/lower.log" 2>&1
	lower_status=$?
	set -e
	printf '%s lower_status=%s\n' "$entry" "$lower_status" \
		>> "$result/summary.txt"
	if test "$lower_status" -ne 0; then
		continue
	fi
	set +e
	llc -march=bpf -filetype=obj "$result/$entry/lowered.ll" \
		-o "$result/$entry/provider.o" \
		> "$result/$entry/codegen.log" 2>&1
	codegen_status=$?
	set -e
	printf '%s codegen_status=%s\n' "$entry" "$codegen_status" \
		>> "$result/summary.txt"
	set +e
	llc-19 -march=bpf -filetype=obj "$result/$entry/lowered.ll" \
		-o "$result/$entry/provider-llvm19.o" \
		> "$result/$entry/codegen-llvm19.log" 2>&1
	codegen19_status=$?
	set -e
	printf '%s codegen19_status=%s\n' "$entry" "$codegen19_status" \
		>> "$result/summary.txt"
done
cat "$result/summary.txt"
