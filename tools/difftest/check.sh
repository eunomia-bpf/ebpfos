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

# The self-tested kind set is trace.c's dispatch set, so a renamed or added
# kind cannot silently drop out of the self-test (a typo'd kind used to
# generate an empty trace and pass vacuously).
kinds=$(python3 - "$here/trace.c" <<'PY'
import re, sys
found = re.findall(r'strcmp\(kind, "([a-z_]+)"\)', open(sys.argv[1]).read())
order = ["pipe", "eventfd", "block", "char", "net", "veth"]
if sorted(found) != sorted(order):
    print(f"SELFTEST_FAIL kind-set drift: trace.c={sorted(set(found))} "
          f"expected={sorted(order)}", file=sys.stderr)
    sys.exit(1)
print(" ".join(order))
PY
) || failed=1

for kind in $kinds; do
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
