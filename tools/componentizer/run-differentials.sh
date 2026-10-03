#!/bin/sh
# SPDX-License-Identifier: GPL-2.0
# Randomized native differentials for what the P lifter and the U lifts do.
#
# Each test builds its pass, runs it on exact x86 inline-asm templates, then
# executes the original template and the lifted IR natively in userspace over
# random inputs and reports the failing input on divergence.  Host/userspace
# only, no KVM.
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
failed=0
for test in plan/test_asm_lifter.py sections/test.py sections/test_alternative.py imports/test_machine_lower.py; do
	if python3 "$here/$test"; then
		:
	else
		echo "DIFFERENTIAL_FAIL $test"
		failed=1
	fi
done
[ "$failed" -eq 0 ] && echo "DIFFERENTIALS_PASS"
exit "$failed"
