#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname "$0")/../.." && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT HUP INT TERM

${CC:-cc} -std=c11 -Wall -Wextra -Werror -I"$ROOT/cmd" \
	"$ROOT/tests/marker-transport/atomic-record-test.c" \
	-Wl,--wrap=write -o "$TMP/atomic-record-test"
"$TMP/atomic-record-test"

if grep -Eq 'printf\("EBPFOS_' \
	"$ROOT/cmd/ebpfos-file-streaming-test.c"; then
	echo "critical streaming marker still uses non-record stdio" >&2
	exit 1
fi
if grep -Eq 'printf\("EBPFOS_COMPONENT_CALL_PROFILE_PASS' \
	"$ROOT/cmd/ebpfos-executor-root-test.c"; then
	echo "critical component-call marker still uses non-record stdio" >&2
	exit 1
fi
if grep -Eq '(puts|printf)\("EBPFOS_EXECUTOR_ROOT_(LIFETIME|BOUNDARY)' \
	"$ROOT/cmd/ebpfos-executor-root-test.c"; then
	echo "critical executor-root lifetime/boundary marker still uses stdio" >&2
	exit 1
fi
echo "EBPFOS_MARKER_SOURCE_PASS critical_records=ATOMIC"
