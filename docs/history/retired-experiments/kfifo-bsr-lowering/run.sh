#!/bin/sh
# SPDX-License-Identifier: MIT
# The generic C++ LLVM MC lifter handles BSR; no textual IR substitution.
set -eu
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
canonical=${1:?canonical directory containing linked-ir.bc required}
result=$(realpath -m "${2:?result directory required}")
build="$root/.build/u-kfifo-bsr-probe"
mkdir -p "$result" "$build"
exec 8>"$build/.output.lock"
flock 8
rm -f -- "$build/ctlz.bc" "$build/original.bpf.o" "$build/ctlz.bpf.o" \
    "$build/original-llvm19.bpf.o" "$build/ctlz-llvm19.bpf.o"
sh "$root/experiments/kfifo-source-closure/run.sh" "$canonical" \
    "$result/compiler" > "$result/compiler-summary.txt"
input="$result/compiler/__kfifo_init/source.ll"
lifted="$result/compiler/__kfifo_init/lowered.ll"
test -s "$input" && test -s "$lifted"
# Kept filename is the diagnostic's output, never a Python transformation.
ln -sfn "$(readlink -f "$lifted")" "$result/ctlz.ll"
llvm-as-18 "$result/ctlz.ll" -o "$build/ctlz.bc"
ln -sfn "$build/ctlz.bc" "$result/ctlz.bc"
ulimit -c 0
set +e
llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj "$input" \
    -o "$build/original.bpf.o" > "$result/original-codegen.log" 2>&1
original18=$?
llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj "$lifted" \
    -o "$build/ctlz.bpf.o" > "$result/ctlz-codegen.log" 2>&1
lifted18=$?
original19=NA
lifted19=NA
if command -v llc-19 >/dev/null 2>&1; then
    llc-19 -mtriple=bpf -mcpu=v3 -filetype=obj "$input" \
        -o "$build/original-llvm19.bpf.o" > "$result/original-llvm19-codegen.log" 2>&1
    original19=$?
    llc-19 -mtriple=bpf -mcpu=v3 -filetype=obj "$lifted" \
        -o "$build/ctlz-llvm19.bpf.o" > "$result/ctlz-llvm19-codegen.log" 2>&1
    lifted19=$?
fi
set -e
for artifact in original.bpf.o ctlz.bpf.o original-llvm19.bpf.o ctlz-llvm19.bpf.o; do
    ln -sfn "$build/$artifact" "$result/$artifact"
done
printf 'llvm18_original_status=%s\nllvm18_lifted_status=%s\nllvm19_original_status=%s\nllvm19_lifted_status=%s\n' \
    "$original18" "$lifted18" "$original19" "$lifted19" > "$result/summary.txt"
sha256sum "$input" "$lifted" "$result/ctlz.bc" > "$result/identity.txt"
cat "$result/summary.txt"
