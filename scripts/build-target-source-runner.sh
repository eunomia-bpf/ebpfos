#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
PACKAGE=${1:?source component package is required}
OUTPUT=${2:?runner output is required}
CC=${CC:-cc}

case "$PACKAGE" in /*) ;; *) PACKAGE="$ROOT/$PACKAGE" ;; esac
case "$OUTPUT" in /*) ;; *) OUTPUT="$ROOT/$OUTPUT" ;; esac
test -s "$PACKAGE/source-component.generated.h"
test -s "$PACKAGE/source-component.bpf.o"
mkdir -p "$(dirname -- "$OUTPUT")"
"$CC" -static -O2 -g0 -Wall -Wextra -Werror \
	-I"$PACKAGE" -I"$ROOT/cmd" \
	"$ROOT/cmd/ebpfos-target-source-test.c" \
	"$ROOT/cmd/ebpfos-elf.c" "$ROOT/cmd/ebpfos-sha256.c" \
	-o "$OUTPUT"
readelf -h "$OUTPUT" | grep -Eq 'Type:[[:space:]]+EXEC'
if readelf -l "$OUTPUT" | grep -q 'INTERP'; then
	echo "target source runner must be static" >&2
	exit 2
fi
printf '%s\n' "EBPFOS_TARGET_SOURCE_RUNNER_PASS sha256=$(sha256sum "$OUTPUT" | awk '{print $1}')"
