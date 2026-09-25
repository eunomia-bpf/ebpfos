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
# The gate must refuse a runtime that carries no independently verified native
# code, because such a runtime is the successor interpreter alone; recording its
# workload would measure the wrong implementation.  The first invocation below
# reaches that check and must refuse without creating a result path.  The second
# supplies a placed-native record and must get past the check, which is visible
# as the result path already existing when a later stage fails.
native="$tmp/native"
mkdir -p "$native/kernel/arch/x86/boot" "$native/initramfs-root/bin" \
	"$native/runtime" "$native/contract"
printf 'kernel\n' >"$native/kernel/arch/x86/boot/bzImage"
printf 'CONFIG_X86_IOPL_IOPERM=y\nCONFIG_DEVPORT=y\n' >"$native/kernel/.config"
printf '{"kernel_commit":"%s"}\n' \
	"$(printf '0%.0s' 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 \
		21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40)" \
	>"$native/kernel/ebpfos-target-config-lineage.json"
printf '#!/bin/sh\ntrue\nexec /bin/busybox poweroff -f\ntrue\nexec /bin/busybox poweroff -f\ntrue\n' \
	>"$native/initramfs-root/init"
(cd "$native/initramfs-root" && find . -print0 | LC_ALL=C sort -z | \
	cpio --null -o --format=newc --quiet --owner=0:0 --reproducible \
	>"$native/initramfs")
printf 'runtime\n' >"$native/runtime/successor-runtime.bin"
printf '{}\n' >"$native/contract/donor-contract.manifest.json"
printf 'transaction\n' >"$native/contract/root-publication-transaction.bin"
python3 -c '
import json, sys
json.dump({"inputs": {"upstream_jit_native": None}},
          open(sys.argv[1], "w"))
' "$native/runtime/runtime-image.manifest.json"
set +e
SELFHOST_KVM_DEVICE=/dev/null \
	"$root/scripts/run-selfhost-successor-stage-qemu.sh" \
	"$native/kernel" "$native/initramfs" "$native/result-rejected" \
	"$native/runtime" "$native/contract" >"$tmp/stdout" 2>"$tmp/stderr"
status=$?
set -e
test "$status" -eq 1
expected="selfhost-successor-stage: precondition failed (status=1): successor runtime carries independently verified upstream JIT native code"
test "$(tail -n 1 "$tmp/stderr")" = "$expected"
test ! -e "$native/result-rejected"
python3 -c '
import json, sys
json.dump({"inputs": {"upstream_jit_native": {
    "members": [{"entry_capable": True}], "member_count": 1,
    "entry_capable_members": 1}}}, open(sys.argv[1], "w"))
' "$native/runtime/runtime-image.manifest.json"
set +e
SELFHOST_KVM_DEVICE=/dev/null \
	"$root/scripts/run-selfhost-successor-stage-qemu.sh" \
	"$native/kernel" "$native/initramfs" "$native/result-accepted" \
	"$native/runtime" "$native/contract" >"$tmp/stdout" 2>"$tmp/stderr"
status=$?
set -e
# A placed-native record clears the identity check, so the run must now fail on
# a later closure fact (the minimal fixture carries no runtime counts) rather
# than on the native-code precondition.
test "$status" -eq 1
test "$(tail -n 1 "$tmp/stderr")" = "invalid successor mapped_pages"

# A declared workload is only observable through the publication monitor, which
# runs only on the committed path.  Asking for workload evidence without a
# committing run would otherwise return the returning-path pass token with no
# workload oracle at all, so it must be refused before a result path exists.
set +e
SELFHOST_KVM_DEVICE=/dev/null \
SELFHOST_SUCCESSOR_EXPECT_WORKLOAD=1 SELFHOST_SUCCESSOR_COMMIT=0 \
	"$root/scripts/run-selfhost-successor-stage-qemu.sh" \
	"$native/kernel" "$native/initramfs" "$native/result-half-armed" \
	"$native/runtime" "$native/contract" >"$tmp/stdout" 2>"$tmp/stderr"
status=$?
set -e
test "$status" -eq 2
test "$(cat "$tmp/stderr")" = "selfhost-successor-stage: a declared workload requires SELFHOST_SUCCESSOR_COMMIT=1"
test ! -s "$tmp/stdout"
test ! -e "$native/result-half-armed"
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
