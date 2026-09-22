#!/bin/sh
# SPDX-License-Identifier: MIT
#
# The stage cannot load providers through the package APIs, and this is why.
#
# scripts/build-selfhost-successor-donor-loader.sh builds the selfhost stage
# freestanding: -nostdlib -static against the kernel's nolibc.  Loading the
# independently emitted providers needs cmd/ebpfos-package.c, which depends on
# two C library functions nolibc does not provide.  This reproduces that link
# with the stage's own flags and reports the exact unresolved symbols, so the
# blocker is a measured fact rather than a claim in a commit message.
#
#   tests/component-provider-oracle/run-package-link-abi.sh [kernel-dir]
#
# It exits non-zero while the dependency stands.  That is the point: the stage
# authenticates the provider set it is given (run-continuation-segment.sh) and
# cannot prepare it, and nothing in this lane can change which objects the
# build links or what nolibc exports.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
KERNEL=${1:-"$ROOT/kernel"}
NOLIBC="$KERNEL/tools/include/nolibc"
WORK=$(mktemp -d)
trap 'rm -rf -- "$WORK"' EXIT HUP INT TERM

test -f "$NOLIBC/nolibc.h"
mkdir -p "$WORK/linux"
cp "$KERNEL/include/uapi/linux/ebpfos_runtime.h" "$WORK/linux/"

# The stage's exact compilation flags, from the donor loader build script.
set +e
cc -Os -fno-asynchronous-unwind-tables -fno-ident -nostdlib -static \
	-Wall -Wextra \
	-include "$NOLIBC/nolibc.h" \
	-I"$ROOT/cmd" -I"$WORK" -I"$NOLIBC" \
	"$ROOT/cmd/ebpfos-package.c" "$ROOT/cmd/ebpfos-json.c" \
	"$ROOT/cmd/ebpfos-sha256.c" \
	-lgcc -o "$WORK/package" >"$WORK/log" 2>&1
status=$?
set -e

# `main` is expected to be unresolved: nothing here supplies one.
missing=$(sed -n 's/.*undefined reference to `\([a-z_]*\).*/\1/p' "$WORK/log" \
	| grep -v '^main$' | sort -u | tr '\n' ' ')

if [ "$status" -eq 0 ]; then
	printf 'EBPFOS_PACKAGE_LINK_ABI_RESOLVED\n'
	printf 'the package now links freestanding; the stage can prepare providers\n'
	exit 0
fi

printf 'EBPFOS_PACKAGE_LINK_ABI_BLOCKED missing=%s\n' "$missing" >&2
for symbol in $missing; do
	printf '  %s: ' "$symbol" >&2
	if grep -q "$symbol" "$ROOT/cmd/ebpfos-package.c"; then
		grep -n "$symbol" "$ROOT/cmd/ebpfos-package.c" | head -2 \
			| sed 's/^/    cmd\/ebpfos-package.c:/' >&2
	fi
	if grep -rq "\b$symbol\b" "$NOLIBC"; then
		printf 'present in nolibc\n' >&2
	else
		printf 'absent from nolibc\n' >&2
	fi
done
printf 'the stage builds -nostdlib -static against nolibc, so these cannot resolve\n' >&2

# The second impossibility, measured from the live uapi header rather than
# asserted: even a stage that could prepare the providers has nowhere to put
# the binding it verified.  The successor publish and commit requests carry an
# epoch and a transaction digest and no provider or continuation field, so the
# continuation identity cannot cross the ioctl boundary.
header="$KERNEL/include/uapi/linux/ebpfos_runtime.h"
for request in successor_publish successor_commit; do
	fields=$(sed -n "/struct ebpfos_runtime_$request {/,/^};/p" "$header" 		| grep -cE 'continuation|provider|role_type' || true)
	printf 'ebpfos_runtime_%s: continuation/provider fields=%s\n' 		"$request" "$fields" >&2
done
printf 'the successor publication ABI carries an epoch and a digest only\n' >&2
exit 1
