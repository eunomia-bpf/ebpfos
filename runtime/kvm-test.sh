#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
kernel_out=${1:?kernel output directory required}
result=${2:?result directory required}
mkdir -p "$result"
failed=0
run_test() {
	name=$1
	shift
	if "$@" >"$result/$name.log" 2>&1; then
		printf 'PASS %s raw=%s\n' "$name" "$result/$name.log"
	else
		printf 'FAIL %s raw=%s\n' "$name" "$result/$name.log"
		failed=1
	fi
}
run_test runtime-control "$root/tests/component-runtime/run-kvm.sh" \
	"$kernel_out" "$result/runtime-control"
run_test component-call "$root/tests/component-call-execution/run-kvm.sh" \
	"$kernel_out"
run_test component-call-nontail "$root/tests/component-call-execution/run-kvm.sh" \
	"$kernel_out" nontail
run_test component-call-noop "$root/tests/component-call-execution/run-kvm.sh" \
	"$kernel_out" noop
run_test component-two-role \
	"$root/tests/component-closure-entrypoints/run-dispatch-kvm.sh" \
	"$kernel_out" "$result/component-two-role"
run_test component-two-role-runtime \
	"$root/tests/component-closure-entrypoints/run-dispatch-kvm.sh" \
	"$kernel_out" "$result/component-two-role-runtime" api
run_test component-replace "$root/tests/component-runtime-replace/run-kvm.sh" \
	"$kernel_out" "$result/component-replace"
run_test component-multimap-lease "$root/tests/component-multimap-lease/run-kvm.sh" \
	"$kernel_out" "$result/component-multimap-lease"
run_test component-irq-admission "$root/tests/component-irq-admission/run-kvm.sh" \
	"$kernel_out" "$result/component-irq-admission"
run_test component-native-drain \
	sh "$root/tests/component-native-drain/run-kvm.sh" \
	"$kernel_out" "$result/component-native-drain"
exit "$failed"
