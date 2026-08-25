#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
CONTRACT=${1:?successor donor contract directory required}
OUTPUT=${2:?successor donor loader output required}
KERNEL=${3:-"$ROOT/kernel"}
INCLUDE=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-selfhost-loader.XXXXXX")
trap 'rm -rf -- "$INCLUDE"' EXIT HUP INT TERM

test -f "$CONTRACT/successor-donor-contract.h"
test ! -L "$OUTPUT"
mkdir -p "$INCLUDE/linux" "$(dirname -- "$OUTPUT")"
test -f "$KERNEL/include/uapi/linux/ebpfos_runtime.h"
cp "$KERNEL/include/uapi/linux/ebpfos_runtime.h" "$INCLUDE/linux/"
cc -O2 -static -Wall -Wextra -Werror \
	-I"$ROOT/cmd" -I"$CONTRACT" -I"$INCLUDE" \
	"$ROOT/cmd/ebpfos-selfhost-stage.c" "$ROOT/cmd/ebpfos-sha256.c" \
	-o "$OUTPUT"
printf '%s\n' \
	"EBPFOS_SELFHOST_DONOR_LOADER_PASS sha256=$(sha256sum "$OUTPUT" | awk '{print $1}')"
