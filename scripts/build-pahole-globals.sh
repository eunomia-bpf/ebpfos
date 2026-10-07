#!/bin/sh
# SPDX-License-Identifier: MIT
# Build upstream pahole with the global_var BTF encoder feature.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
work=${1:-"$root/.build/pahole-globals-upstream"}
mkdir -p "$work"
work=$(realpath "$work")
if [ ! -f "$work/src/CMakeLists.txt" ]; then
    git clone --depth 1 --branch v1.31 https://github.com/acmel/dwarves.git "$work/src" >&2
fi
cmake -S "$work/src" -B "$work/build" -DCMAKE_BUILD_TYPE=Release >&2
cmake --build "$work/build" --target pahole -j2 >&2
printf '%s\n' "$work/build/pahole"
