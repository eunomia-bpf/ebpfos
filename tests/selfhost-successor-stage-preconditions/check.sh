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

set +e
make -s -C "$root" selfhost-successor-component-inputs \
	SELFHOST_SUCCESSOR_ENTRYPOINT_ROLE_CONTRACT="$tmp/missing-roles" \
	SELFHOST_SUCCESSOR_CONTINUATION_EDGE_CONTRACT="$tmp/missing-edge-contract" \
	SELFHOST_SUCCESSOR_ENTRYPOINT_PROGRAM_SET="$tmp/missing-set" \
	SELFHOST_SUCCESSOR_CONTINUATION_EDGES="$tmp/missing-edges" \
	>"$tmp/stdout" 2>"$tmp/stderr"
status=$?
set -e
test "$status" -eq 2
grep -q "authenticated entrypoint role contract is required" "$tmp/stderr"
test ! -s "$tmp/stdout"

printf '[]\n' >"$tmp/program-set.json"
printf '[]\n' >"$tmp/continuation-edges.json"
printf '[]\n' >"$tmp/entrypoint-roles.json"
printf '[]\n' >"$tmp/continuation-edge-contract.json"
make -s -C "$root" selfhost-successor-component-inputs \
	SELFHOST_SUCCESSOR_ENTRYPOINT_ROLE_CONTRACT="$tmp/entrypoint-roles.json" \
	SELFHOST_SUCCESSOR_CONTINUATION_EDGE_CONTRACT="$tmp/continuation-edge-contract.json" \
	SELFHOST_SUCCESSOR_ENTRYPOINT_PROGRAM_SET="$tmp/program-set.json" \
	SELFHOST_SUCCESSOR_CONTINUATION_EDGES="$tmp/continuation-edges.json"
