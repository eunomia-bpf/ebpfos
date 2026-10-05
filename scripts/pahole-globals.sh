#!/bin/sh
# SPDX-License-Identifier: MIT
# Kbuild supplies its normal flags. pahole unions repeated feature options.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
binary=${PAHOLE_BINARY:-"$root/.build/pahole-globals/build/pahole"}
patch=$root/tools/componentizer/whole_kernel/pahole-native-vars.patch
applied=$root/.build/pahole-globals/applied.patch
if [ ! -x "$binary" ] || { [ -z "${PAHOLE_BINARY:-}" ] && ! cmp -s "$patch" "$applied"; }; then
    binary=$(sh "$root/scripts/build-pahole-globals.sh")
fi
exec "$binary" --btf_features=global_var "$@"
