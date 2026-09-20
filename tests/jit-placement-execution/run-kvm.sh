#!/bin/sh
# SPDX-License-Identifier: MIT
# Runs the placement execution probe in real KVM. The kernel needs
# CONFIG_EBPFOS_JIT_PLACE (and so CONFIG_EBPFOS) plus CONFIG_NET for the
# baseline BPF_PROG_TEST_RUN.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
KERNEL_OUT=${1:?kernel output required}
RESULT=${2:?new result directory required}
PROBE=${3:-"$ROOT/tests/jit-placement-execution/probe_place.c"}
STAGE=$(mktemp -d)
trap 'rm -rf -- "$STAGE"' EXIT HUP INT TERM
mkdir "$RESULT"
mkdir -p "$STAGE/root/bin" "$STAGE/root/dev" "$STAGE/include/linux"
cp "$ROOT/kernel/include/uapi/linux/bpf.h" "$ROOT/kernel/include/uapi/linux/ebpfos.h" \
	"$STAGE/include/linux/"
cc -Os -nostdlib -static -Wall -Wextra -Werror \
	-include "$ROOT/kernel/tools/include/nolibc/nolibc.h" -I"$STAGE/include" \
	"$PROBE" -lgcc -o "$STAGE/root/bin/probe"
cp /usr/bin/busybox "$STAGE/root/bin/"
printf '%s\n' '#!/bin/busybox sh' '/bin/busybox mount -t devtmpfs devtmpfs /dev' \
	'/bin/probe; echo probe_exit=$?' \
	'/bin/busybox sync' '/bin/busybox sleep 1' \
	'/bin/busybox reboot -f' > "$STAGE/root/init"
chmod +x "$STAGE/root/init"
(cd "$STAGE/root" && find . -print0 | LC_ALL=C sort -z | \
	cpio --null -o --format=newc --quiet --owner=0:0) > "$STAGE/initramfs.cpio"
printf '%s\n' "qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 2048M -kernel $KERNEL_OUT/arch/x86/boot/bzImage -initrd initramfs.cpio -append 'console=ttyS0,115200 panic=-1 rdinit=/init' -nographic -no-reboot" > "$RESULT/command.txt"
sha256sum "$PROBE" \
	"$KERNEL_OUT/arch/x86/boot/bzImage" "$KERNEL_OUT/.config" > "$RESULT/identity.txt"
timeout 180 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 2048M \
	-kernel "$KERNEL_OUT/arch/x86/boot/bzImage" -initrd "$STAGE/initramfs.cpio" \
	-append 'console=ttyS0,115200 panic=-1 rdinit=/init' -nographic -no-reboot \
	> "$RESULT/stdout.txt" 2> "$RESULT/stderr.txt"
grep -q '^probe_exit=0' "$RESULT/stdout.txt"
# A placement that frees a copy somebody is still inside shows up here and
# nowhere else: the probe's own result stays green while the kernel falls over.
! grep -qE '^(Oops|BUG:|general protection fault)' "$RESULT/stdout.txt"
