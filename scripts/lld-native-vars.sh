#!/bin/sh
# SPDX-License-Identifier: MIT
# Full-LTO debug metadata emission; ordinary ELF links are passed through.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
plugin=${EBPFOS_NATIVE_VAR_DEBUG_PLUGIN:-$(sh "$root/scripts/build-native-var-debug.sh")}
exec "${EBPFOS_NATIVE_LLD:-ld.lld}" --threads=4 --load-pass-plugin="$plugin" "$@"
