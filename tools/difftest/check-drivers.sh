#!/bin/sh
# SPDX-License-Identifier: MIT
# check-drivers.sh - the differential drivers must reference live sources.
#
# The char/net/veth drivers list each source path in DIFTTEST_COMPONENT_SRC.
# A removed source (e.g. cmd/ebpfos-sha256.c, dropped in 2edf90a1) leaves the
# driver unable to compile, which only shows up at KVM-run time.  Assert every
# path a driver names exists, and that the driver invokes kvm-run.sh.
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH='' cd -- "$here/../.." && pwd)
failed=0

for driver in \
	experiments/modules/char/run-difftest-kvm.sh \
	experiments/modules/net/run-difftest-kvm.sh \
	experiments/modules/net/run-difftest-veth-kvm.sh; do
	path="$root/$driver"
	if [ ! -r "$path" ]; then
		echo "DRIVER_FAIL missing $driver"
		failed=1
		continue
	fi
	if ! grep -q 'tools/difftest/kvm-run.sh' "$path"; then
		echo "DRIVER_FAIL $driver does not invoke kvm-run.sh"
		failed=1
	fi
	for ref in $(
		grep -o '\$ROOT/[A-Za-z0-9_./-]*' "$path" |
			sed 's#^\$ROOT/##' | grep -E '\.(c|h|a)$' || true
	); do
		if [ ! -e "$root/$ref" ]; then
			echo "DRIVER_FAIL $driver references missing $ref"
			failed=1
		fi
	done
done

[ "$failed" -eq 0 ] && echo "DIFTTEST_DRIVERS_PASS"
exit "$failed"
