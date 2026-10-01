#!/bin/sh
# SPDX-License-Identifier: MIT
# check.sh - self-test of the differential comparator itself.
#   1. linux vs linux must report zero divergences.
#   2. linux vs buggy must be caught.
# Exits 0 only if both hold.
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
out=${DIFTTEST_OUT:-$(mktemp -d "${TMPDIR:-/tmp}/difftest-check.XXXXXX")}
mkdir -p "$out"
failed=0

if DIFTTEST_OUT="$out/self" "$here/run.sh" 7 400 linux linux > "$out/self.out" 2>&1
then
	cat "$out/self.out"
else
	echo "SELFTEST_FAIL linux-vs-linux diverged"; cat "$out/self.out"; failed=1
fi

if DIFTTEST_OUT="$out/buggy" "$here/run.sh" 7 400 linux buggy > "$out/buggy.out" 2>&1
then
	echo "SELFTEST_FAIL buggy adapter not caught"; cat "$out/buggy.out"; failed=1
else
	cat "$out/buggy.out"
fi

[ "$failed" -eq 0 ] && echo "DIFTTEST_SELFTEST_PASS out=$out"
exit "$failed"
