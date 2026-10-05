#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
work=${1:-"$root/.build/native-var-debug"}
mkdir -p "$work"
work=$(realpath "$work")
source=$root/tools/componentizer/whole_kernel/native_var_debug.cpp
header=$root/tools/componentizer/whole_kernel/native_storage_debug.h
config=${LLVM_CONFIG:-llvm-config}
version=$($config --version)
if [ ! -f "$work/native_var_debug.so" ] || ! cmp -s "$source" "$work/source.cpp" ||
   ! cmp -s "$header" "$work/native_storage_debug.h" ||
   [ "$(cat "$work/llvm-version.txt" 2>/dev/null || :)" != "$version" ]; then
    temporary=$(mktemp "$work/.native-var-debug.XXXXXX.so")
    trap '[ ! -e "$temporary" ] || rm -- "$temporary"' EXIT HUP INT TERM
    ${CXX:-clang++} -shared -fPIC -O2 "$source" -o "$temporary" \
        $($config --cxxflags --ldflags --libs core passes) -Wl,-z,defs >&2
    mv "$temporary" "$work/native_var_debug.so"
    cp "$source" "$work/source.cpp"
    cp "$header" "$work/native_storage_debug.h"
    printf '%s\n' "$version" > "$work/llvm-version.txt"
fi
printf '%s\n' "$work/native_var_debug.so"
