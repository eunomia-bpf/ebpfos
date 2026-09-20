#!/bin/sh
# SPDX-License-Identifier: MIT
#
# The donor/runtime path, checked against main and against the published kernel
# identity.
#
# Two things can silently invalidate a placement result without any test
# failing: the compiler service binary drifting from the tree it claims to be
# built from, and the boot kernel not being the one whose identity was
# published.  Both produce a perfectly healthy-looking PUBLISH_PASS that is
# evidence about something other than what it says.  So check them, cheaply,
# before the run that matters.
#
#   tests/jit-placement-execution/verify-donor-path.sh [kernel-out] [donor-dir]
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
KERNEL_OUT=${1:-$ROOT/.build/kernel-x86_64-jitplace-20f282c95}
DONOR=${2:-$ROOT/.build/jit-placement-donor-65ff}
IDENTITY=$ROOT/results/jit-placement-kernel-20f282c95/identity.txt
STAGE=$(mktemp -d)
trap 'rm -rf -- "$STAGE"' EXIT HUP INT TERM

published() { awk -v k="$1" '$1 == k { print $2 }' "$IDENTITY"; }
actual() { sha256sum "$1" | awk '{print $1}'; }

for pair in "vmlinux_sha256 $KERNEL_OUT/vmlinux" \
	    "bzimage_sha256 $KERNEL_OUT/arch/x86/boot/bzImage" \
	    "config_sha256 $KERNEL_OUT/.config"; do
	key=${pair%% *}
	file=${pair#* }
	want=$(published "$key")
	have=$(actual "$file")
	if [ "$want" != "$have" ]; then
		echo "EBPFOS_DONOR_PATH_WRONG $key published=$want actual=$have" >&2
		exit 1
	fi
	echo "$key $have"
done

# The service must be the tree's own output, not a binary that happens to sit
# in .build.  It records the verifier and x86 JIT source hashes at build time,
# so a rebuild that differs means one of those moved under the staged copy.
"$ROOT/scripts/build-upstream-jit-compiler.sh" "$ROOT/kernel" \
	"$STAGE/ebpfos-upstream-jit-compiler" > /dev/null
if ! cmp -s "$STAGE/ebpfos-upstream-jit-compiler" \
	    "$DONOR/ebpfos-upstream-jit-compiler"; then
	echo "EBPFOS_DONOR_PATH_WRONG compiler staged=$(actual "$DONOR/ebpfos-upstream-jit-compiler") rebuilt=$(actual "$STAGE/ebpfos-upstream-jit-compiler")" >&2
	exit 1
fi
echo "compiler_sha256 $(actual "$DONOR/ebpfos-upstream-jit-compiler")"

# The staged runtime-check requests name this kernel's symbols, which is what
# makes them usable as a control the moment a real request needs comparing to.
for request in "$DONOR"/upstream-jit-request*.bin; do
	test -e "$request" || continue
	python3 "$ROOT/tests/jit-placement-execution/audit_request_identity.py" \
		"$request" "$KERNEL_OUT/vmlinux" > /dev/null
	echo "request_ok $(basename "$request")"
done

printf '%s\n' 'EBPFOS_DONOR_PATH_PASS'
