#!/bin/sh
# SPDX-License-Identifier: MIT
# check.sh - self-test of the differential comparator itself.
# For every trace kind:
#   1. linux vs linux must report zero divergences.
#   2. linux vs buggy must be caught.
# Exits 0 only if all hold.
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
out=${DIFTTEST_OUT:-$(mktemp -d "${TMPDIR:-/tmp}/difftest-check.XXXXXX")}
mkdir -p "$out"
failed=0

for kind in pipe eventfd block char net veth; do
	if DIFTTEST_OUT="$out/$kind-self" "$here/run.sh" "$kind" 7 400 \
			linux linux > "$out/$kind-self.out" 2>&1
	then
		cat "$out/$kind-self.out"
	else
		echo "SELFTEST_FAIL $kind linux-vs-linux diverged"
		cat "$out/$kind-self.out"
		failed=1
	fi

	if DIFTTEST_OUT="$out/$kind-buggy" "$here/run.sh" "$kind" 7 400 \
			linux buggy > "$out/$kind-buggy.out" 2>&1
	then
		echo "SELFTEST_FAIL $kind buggy adapter not caught"
		cat "$out/$kind-buggy.out"
		failed=1
	else
		cat "$out/$kind-buggy.out"
	fi
done

# Every passing generated package must have a differential (see packages.tsv).
"$here/check-coverage.sh" || failed=1

# The char/net/veth drivers must reference only live sources.
"$here/check-drivers.sh" || failed=1

[ "$failed" -eq 0 ] && echo "DIFTTEST_SELFTEST_PASS out=$out"
exit "$failed"
