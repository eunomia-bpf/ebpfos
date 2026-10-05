#!/bin/sh
# SPDX-License-Identifier: MIT
# Build upstream pahole with the global_var BTF encoder feature.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
work=${1:-"$root/.build/pahole-globals"}
mkdir -p "$work"
work=$(realpath "$work")
if [ ! -f "$work/src/CMakeLists.txt" ]; then
    git clone --depth 1 --branch v1.31 https://github.com/acmel/dwarves.git "$work/src" >&2
fi
patch=$root/tools/componentizer/whole_kernel/pahole-native-vars.patch
applied=$work/applied.patch
if git -C "$work/src" apply --unidiff-zero --check "$patch" 2>/dev/null; then
    git -C "$work/src" apply --unidiff-zero "$patch"
elif git -C "$work/src" apply --unidiff-zero --reverse --check "$patch" 2>/dev/null; then
    :
elif [ -f "$applied" ] && git -C "$work/src" apply --unidiff-zero --reverse --check "$applied" 2>/dev/null; then
    git -C "$work/src" apply --unidiff-zero --reverse "$applied"
    git -C "$work/src" apply --unidiff-zero "$patch"
else
    git -C "$work/src" apply --unidiff-zero --reverse --check "$patch"
fi
cmake -S "$work/src" -B "$work/build" -DCMAKE_BUILD_TYPE=Release >&2
cmake --build "$work/build" --target pahole -j2 >&2
cp "$patch" "$applied"
printf '%s\n' "$work/build/pahole"
