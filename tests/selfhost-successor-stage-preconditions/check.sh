#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-stage-preconditions.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT HUP INT TERM
missing="$tmp/missing-kvm"
result="$tmp/result"

set +e
SELFHOST_KVM_DEVICE="$missing" \
	"$root/scripts/run-selfhost-successor-stage-qemu.sh" \
	"$tmp/kernel" "$tmp/initramfs" "$result" "$tmp/runtime" \
	"$tmp/contract" >"$tmp/stdout" 2>"$tmp/stderr"
status=$?
set -e

test "$status" -eq 1
test ! -s "$tmp/stdout"
test ! -e "$result"
expected="selfhost-successor-stage: precondition failed (status=1): KVM device is a character device: $missing"
test "$(cat "$tmp/stderr")" = "$expected"

set +e
SELFHOST_KVM_DEVICE=/dev/null \
	"$root/scripts/run-selfhost-successor-stage-qemu.sh" \
	"$tmp/kernel" "$tmp/initramfs" "$result" "$tmp/runtime" \
	"$tmp/contract" >"$tmp/stdout" 2>"$tmp/stderr"
status=$?
set -e
test "$status" -eq 1
test ! -s "$tmp/stdout"
expected="selfhost-successor-stage: precondition failed (status=1): donor kernel image is non-empty: $tmp/kernel/arch/x86/boot/bzImage"
test "$(cat "$tmp/stderr")" = "$expected"
sh -n "$root/scripts/run-selfhost-successor-stage-qemu.sh"
python3 "$root/tests/selfhost-successor-stage-preconditions/check-build-wiring.py"
