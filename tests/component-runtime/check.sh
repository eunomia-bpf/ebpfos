#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
out=$(mktemp "${TMPDIR:-/tmp}/component-runtime.XXXXXX")
trap 'rm -f "$out"' EXIT HUP INT TERM
cc -std=c11 -O2 -Wall -Wextra -Werror -pthread \
	-I"$root/runtime/link/include" "$root/tests/component-runtime/test-control.c" \
	"$root/runtime/link/ebpfos_runtime.c" -o "$out"
"$out"
