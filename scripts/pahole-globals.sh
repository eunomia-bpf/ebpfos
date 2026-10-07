#!/bin/sh
# SPDX-License-Identifier: MIT
# Kbuild supplies its normal flags. pahole unions repeated feature options.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
binary=${PAHOLE_BINARY:-"$root/.build/pahole-globals-upstream/build/pahole"}
if [ ! -x "$binary" ]; then
    binary=$(sh "$root/scripts/build-pahole-globals.sh")
fi
exec "$binary" --btf_features=global_var "$@"
