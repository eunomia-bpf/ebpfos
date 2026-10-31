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
# Keep the native encoder on the same maintained implementation as callers.
# In particular, consistent_func needs the x86 value ABI before checking
# parameter locations; otherwise valid by-value stack records lose their FUNC.
for name in pahole-static-storage.patch pahole-native-abi.patch pahole-linkage-name.patch; do
    patch_file="$root/tools/componentizer/native_set/$name"
    if ! patch -R --dry-run --force --batch -s -d "$work/src" -p1 < "$patch_file" >/dev/null 2>&1; then
        patch --dry-run --force --batch -s -d "$work/src" -p1 < "$patch_file" >&2
        patch --force --batch -d "$work/src" -p1 < "$patch_file" >&2
    fi
done
cmake -S "$work/src" -B "$work/build" -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF >&2
cmake --build "$work/build" --target pahole >&2
printf '%s\n' "$work/build/pahole"
