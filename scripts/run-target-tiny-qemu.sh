#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
OUT=${1:-"$ROOT/.build/kernel-x86_64-target-tiny"}
INITRAMFS=${2:-"$ROOT/.build/target-tiny/initramfs.cpio.gz"}
RESULT_DIR=${3:-"$ROOT/results/target-tiny-$(date -u +%Y%m%dT%H%M%SZ)"}
VMLINUX="$OUT/vmlinux"
BZIMAGE="$OUT/arch/x86/boot/bzImage"
LINEAGE="$OUT/ebpfos-target-config-lineage.json"

test -c /dev/kvm
test -s "$VMLINUX"
test -s "$BZIMAGE"
test -s "$INITRAMFS"
test -s "$LINEAGE"
test ! -e "$RESULT_DIR"
mkdir -p "$RESULT_DIR"
cp "$LINEAGE" "$RESULT_DIR/config-lineage.json"

parent_sha=$(git -C "$ROOT" rev-parse HEAD)
kernel_sha=$(git -C "$ROOT/kernel" rev-parse HEAD)
parent_dirty=false
kernel_dirty=false
test -z "$(git -C "$ROOT" status --porcelain --untracked-files=all)" || parent_dirty=true
test -z "$(git -C "$ROOT/kernel" status --porcelain --untracked-files=all)" || kernel_dirty=true
config_sha=$(sha256sum "$OUT/.config" | awk '{print $1}')
vmlinux_sha=$(sha256sum "$VMLINUX" | awk '{print $1}')
bzimage_sha=$(sha256sum "$BZIMAGE" | awk '{print $1}')
initramfs_sha=$(sha256sum "$INITRAMFS" | awk '{print $1}')
tinyconfig_sha=$(sha256sum "$OUT/tinyconfig.baseline" | awk '{print $1}')
seed_config_sha=$(sha256sum "$OUT/ebpfos-seed.config" | awk '{print $1}')
lineage_sha=$(sha256sum "$LINEAGE" | awk '{print $1}')
koperation_executor=$(sed -n 's/.*"koperation_executor":"\([^"]*\)".*/\1/p' "$LINEAGE")
test "$koperation_executor" = GENERATED_PRESENT
runtime_root_expected=${TARGET_TINY_EXPECT_RUNTIME_ROOT:-0}
if [ "$runtime_root_expected" = 1 ]; then
	role_closure=PRODUCT_MVP_OPEN
	handoff=MINIMAL_ROOT_SET_PLUS_IRQ_PORTAL_PERFORMED
	donor_references=NONZERO_UNCLOSED_ROLES
else
	role_closure=NOT_CLAIMED
	handoff=NOT_PERFORMED
	donor_references=NOT_MEASURED
fi
cat >"$RESULT_DIR/command.txt" <<EOF
qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 512M -device isa-debug-exit,iobase=0xf4,iosize=0x01 -kernel $BZIMAGE -initrd $INITRAMFS -append console=ttyS0\ earlyprintk=serial\ panic=-1 -nographic -no-reboot
EOF
cat >"$RESULT_DIR/identity.txt" <<EOF
parent_sha=$parent_sha
kernel_sha=$kernel_sha
parent_dirty=$parent_dirty
kernel_dirty=$kernel_dirty
config_sha256=$config_sha
vmlinux_sha256=$vmlinux_sha
bzimage_sha256=$bzimage_sha
initramfs_sha256=$initramfs_sha
tinyconfig_sha256=$tinyconfig_sha
seed_config_sha256=$seed_config_sha
config_lineage_sha256=$lineage_sha
koperation_executor=$koperation_executor
native_boot=DIAGNOSTIC_ONLY
role_closure=$role_closure
handoff=$handoff
donor_references=$donor_references
source_runtime_expected=${TARGET_TINY_EXPECT_SOURCE:-0}
runtime_root_expected=$runtime_root_expected
EOF

set +e
timeout 120 qemu-system-x86_64 \
	-enable-kvm -cpu host -smp 4 -m 512M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$BZIMAGE" -initrd "$INITRAMFS" \
	-append 'console=ttyS0 earlyprintk=serial panic=-1' \
	-nographic -no-reboot \
	>"$RESULT_DIR/stdout.log" 2>"$RESULT_DIR/stderr.log"
code=$?
set -e
if [ $((code & 1)) -ne 1 ]; then
	printf 'status=failed phase=guest-exit-channel qemu_exit=%s\n' \
		"$code" >"$RESULT_DIR/status.txt"
	exit 1
fi
guest_status=$(((code - 1) / 2))
if [ "$guest_status" -ne 0 ] ||
	{ [ "$runtime_root_expected" = 0 ] &&
	  ! grep -Fq 'EBPFOS_TARGET_TINY_NATIVE_BOOT_DIAGNOSTIC role_closure=NOT_CLAIMED handoff=NOT_PERFORMED' "$RESULT_DIR/stdout.log"; } ||
	{ [ "$runtime_root_expected" = 1 ] &&
	  ! grep -Fq "role_closure=$role_closure roles_closed=0 handoff=$handoff" \
	    "$RESULT_DIR/stdout.log"; } ||
	{ [ "${TARGET_TINY_EXPECT_SOURCE:-0}" = 1 ] &&
	  ! grep -Fq 'EBPFOS_TARGET_SOURCE_RUNTIME_PASS' "$RESULT_DIR/stdout.log"; } ||
	{ [ "$runtime_root_expected" = 1 ] &&
	  ! grep -Fq 'EBPFOS_TARGET_SYSCALL_ROOT_PASS' "$RESULT_DIR/stdout.log"; } ||
	{ [ "$runtime_root_expected" = 1 ] &&
	  ! grep -Fq 'donor_references=NONZERO_UNCLOSED_ROLES roles_closed=0 remaining_roots=' \
	    "$RESULT_DIR/stdout.log"; } ||
	{ [ "$runtime_root_expected" = 1 ] &&
	  ! tr -d '\r' <"$RESULT_DIR/stdout.log" | grep -qx 'A'; } ||
	{ [ "$runtime_root_expected" = 1 ] &&
	  ! tr -d '\r' <"$RESULT_DIR/stdout.log" | grep -qx 'B'; } ||
	grep -Eq 'WARNING:|BUG:|Oops:|not ok' "$RESULT_DIR/stdout.log"; then
	printf 'status=failed qemu_exit=%s guest_exit=%s\n' \
		"$code" "$guest_status" >"$RESULT_DIR/status.txt"
	exit 1
fi
printf 'status=completed qemu_exit=%s guest_exit=0\n' \
	"$code" >"$RESULT_DIR/status.txt"
printf '%s\n' \
	"EBPFOS_TARGET_TINY_KVM_PASS cpus=4 acceleration=KVM guest_status=0 qemu_status=$code native_boot=DIAGNOSTIC_ONLY result=$RESULT_DIR"
