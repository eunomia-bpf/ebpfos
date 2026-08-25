#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

KERNEL_OUT=${1:?donor kernel output required}
INITRAMFS=${2:?donor initramfs required}
RESULT_DIR=${3:?result directory required}
RUNTIME=${4:?successor runtime directory required}
BZIMAGE="$KERNEL_OUT/arch/x86/boot/bzImage"

test -c /dev/kvm
test -s "$BZIMAGE"
test -s "$INITRAMFS"
test -s "$RUNTIME/successor-runtime.bin"
test -s "$RUNTIME/runtime-image.manifest.json"
test ! -e "$RESULT_DIR"
mapped_pages=$(python3 -c '
import json, sys
manifest = json.load(open(sys.argv[1], encoding="utf-8"))
value = manifest.get("counts", {}).get("mapped_pages")
if not isinstance(value, int) or value <= 0:
    raise SystemExit("invalid successor mapped_pages")
print(value)
' "$RUNTIME/runtime-image.manifest.json")
mkdir -p "$RESULT_DIR"
set +e
timeout 120 qemu-system-x86_64 \
	-enable-kvm -cpu host -smp 4 -m 512M -nodefaults -display none \
	-serial stdio -monitor none -kernel "$BZIMAGE" -initrd "$INITRAMFS" \
	-append 'console=ttyS0 earlyprintk=serial panic=-1 memmap=16M$32M' \
	-no-reboot >"$RESULT_DIR/stdout.log" 2>"$RESULT_DIR/stderr.log"
status=$?
set -e
printf '%s\n' "$status" >"$RESULT_DIR/qemu.exit"
test "$status" -eq 0
grep -F 'EBPFOS_SELFHOST_SUCCESSOR_STAGE_PASS' "$RESULT_DIR/stdout.log"
grep -F "mapped_pages=$mapped_pages idt_vectors=256 cpus=4" \
	"$RESULT_DIR/stdout.log"
grep -F 'root_publication=NOT_PERFORMED execution_ready=0' \
	"$RESULT_DIR/stdout.log"
{
	printf 'kernel_sha256=%s\n' "$(sha256sum "$BZIMAGE" | awk '{print $1}')"
	printf 'initramfs_sha256=%s\n' "$(sha256sum "$INITRAMFS" | awk '{print $1}')"
	printf 'runtime_sha256=%s\n' "$(sha256sum "$RUNTIME/successor-runtime.bin" | awk '{print $1}')"
	printf 'qemu_exit=%s\n' "$status"
	printf 'mapped_pages=%s\n' "$mapped_pages"
	printf 'cpus=4\nphysical_stage=PASS\nroot_publication=NOT_PERFORMED\nexecution_ready=0\n'
} >"$RESULT_DIR/evidence.env"
printf '%s\n' "EBPFOS_SELFHOST_SUCCESSOR_STAGE_KVM_PASS result=$RESULT_DIR"
