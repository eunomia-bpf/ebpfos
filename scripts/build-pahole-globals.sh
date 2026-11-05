#!/bin/sh
# SPDX-License-Identifier: MIT
# Retain the encoder's existing named output from the shared toolchain.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
work=${1:-"$root/.build/pahole-globals-upstream"}
mkdir -p "$work/build"
work=$(realpath "$work")
PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" -m tools.toolchain pahole --output "$work/build/pahole"
printf '%s\n' "$work/build/pahole"
