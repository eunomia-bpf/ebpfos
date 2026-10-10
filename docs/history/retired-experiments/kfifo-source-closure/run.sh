#!/bin/sh
# SPDX-License-Identifier: MIT
# Compiler diagnostic: pinned source closures, current C++ passes, no imports.
set -eu
ulimit -c 0
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
canonical=$(realpath "${1:?canonical directory containing linked-ir.bc required}")
result=$(realpath -m "${2:?result directory required}")
build=$(realpath -m "${3:-$root/.build/u-kfifo-source-probe}")
test -s "$canonical/linked-ir.bc"
mkdir -p "$result" "$build"
# Protect this output directory only; other builds and guests are independent.
exec 9>"$build/.output.lock"
flock 9
for item in sections/pass.cpp plan/x86_ir_pass.cpp; do
    case "$item" in sections/*) name=sections ;; *) name=x86 ;; esac
    clang++-18 -O2 -fPIC -shared "$root/tools/componentizer/$item" \
        $(llvm-config-18 --cxxflags --ldflags --system-libs --libs core passes mc mcparser) \
        -Wl,-z,defs -o "$build/$name.so" > "$result/build-$name.log" 2>&1
done
: > "$build/opcodes.tsv"
sha256sum "$canonical/linked-ir.bc" "$build/sections.so" "$build/x86.so" \
    > "$result/identity.txt"
printf 'canonical=%s\nbuild=%s\n' "$canonical" "$build" > "$result/build.txt"
clang-18 --version > "$result/tools.txt"
if command -v llc-19 >/dev/null 2>&1; then
    llc-19 --version >> "$result/tools.txt"
else
    printf 'LLVM 19 backend unavailable\n' >> "$result/tools.txt"
fi
printf 'function\textract\tlower\tcodegen18\tcodegen19\n' > "$result/summary.tsv"
for entry in __kfifo_init __kfifo_in __kfifo_out \
    __kfifo_out_linear __kfifo_skip_r __kfifo_len_r; do
    mkdir -p "$result/$entry" "$build/$entry"
    # A failed round must not leave an older object behind a result link.
    rm -f -- "$build/$entry/source.ll" "$build/$entry/lowered.ll" \
        "$build/$entry/provider.o" "$build/$entry/provider-llvm19.o"
    for artifact in source.ll lowered.ll provider.o provider-llvm19.o; do
        ln -sfn "$build/$entry/$artifact" "$result/$entry/$artifact"
    done
    set +e
    llvm-extract-18 --recursive --func="$entry" "$canonical/linked-ir.bc" \
        -o "$build/$entry.source.bc" > "$result/$entry/extract.log" 2>&1
    extracted=$?
    set -e
    if test "$extracted" -ne 0; then
        printf '%s\t%s\tNA\tNA\tNA\n' "$entry" "$extracted" >> "$result/summary.tsv"
        continue
    fi
    # Retain the original instructions for the separate native diagnostic.
    llvm-dis-18 "$build/$entry.source.bc" -o "$build/$entry/source.ll"
    set +e
    opt-18 -load-pass-plugin="$build/sections.so" \
        -passes=u-section-conventions,verify "$build/$entry.source.bc" \
        -o "$build/$entry.sections.bc" > "$result/$entry/sections.log" 2>&1
    lowered=$?
    if test "$lowered" -eq 0; then
        P_X86_ROOTS="$entry" P_X86_TABLE="$build/opcodes.tsv" \
            opt-18 -load-pass-plugin="$build/x86.so" \
            -passes=p-x86-closure,globaldce,p-x86-lower,verify \
            -S "$build/$entry.sections.bc" -o "$build/$entry/lowered.ll" \
            > "$result/$entry/lower.log" 2>&1
        lowered=$?
    fi
    set -e
    if test "$lowered" -ne 0; then
        printf '%s\t0\t%s\tNA\tNA\n' "$entry" "$lowered" >> "$result/summary.tsv"
        continue
    fi
    set +e
    llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj "$result/$entry/lowered.ll" \
        -o "$build/$entry/provider.o" > "$result/$entry/codegen.log" 2>&1
    codegen18=$?
    codegen19=NA
    if command -v llc-19 >/dev/null 2>&1; then
        llc-19 -mtriple=bpf -mcpu=v3 -filetype=obj "$result/$entry/lowered.ll" \
            -o "$build/$entry/provider-llvm19.o" > "$result/$entry/codegen-llvm19.log" 2>&1
        codegen19=$?
    fi
    set -e
    printf '%s\t0\t0\t%s\t%s\n' "$entry" "$codegen18" "$codegen19" >> "$result/summary.tsv"
done
cat "$result/summary.tsv"
