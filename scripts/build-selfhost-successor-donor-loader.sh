#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
CONTRACT=${1:?successor donor contract directory required}
OUTPUT=${2:?successor donor loader output required}
KERNEL=${3:-"$ROOT/kernel"}
INCLUDE=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-selfhost-loader.XXXXXX")
NOLIBC="$KERNEL/tools/include/nolibc"
trap 'rm -rf -- "$INCLUDE"' EXIT HUP INT TERM

test -f "$CONTRACT/successor-donor-contract.h"
test ! -L "$OUTPUT"
mkdir -p "$INCLUDE/linux" "$(dirname -- "$OUTPUT")"
test -f "$KERNEL/include/uapi/linux/ebpfos_runtime.h"
test -f "$NOLIBC/nolibc.h"
cp "$KERNEL/include/uapi/linux/ebpfos_runtime.h" "$INCLUDE/linux/"
cc -Os -fno-asynchronous-unwind-tables -fno-ident -nostdlib -static \
	-Wall -Wextra -Werror -include "$NOLIBC/nolibc.h" \
	-I"$ROOT/cmd" -I"$CONTRACT" -I"$INCLUDE" -I"$NOLIBC" \
	"$ROOT/cmd/ebpfos-selfhost-stage.c" "$ROOT/cmd/ebpfos-elf.c" \
	"$ROOT/cmd/ebpfos-package.c" "$ROOT/cmd/ebpfos-json.c" \
	"$ROOT/cmd/ebpfos-sha256.c" \
	-lgcc -o "$OUTPUT"
if readelf -lW "$OUTPUT" | grep -q ' INTERP '; then
	echo "selfhost workload must not contain a libc interpreter" >&2
	exit 2
fi
printf '%s\n' \
	"EBPFOS_SELFHOST_DONOR_LOADER_PASS libc=nolibc sha256=$(sha256sum "$OUTPUT" | awk '{print $1}')"
