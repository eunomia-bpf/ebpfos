#!/bin/sh
# SPDX-License-Identifier: MIT
#
# Runs the may_goto loop-bound probes in real KVM. Two programs:
#
#   probe_may_goto_loop.c  a three-instruction loop whose only exit is the
#                          may_goto budget. Establishes that the counter is real,
#                          that it is refreshed rather than counted once, and
#                          that the loop terminates.
#   probe_may_goto.c       an arena-resident pointer-chasing walk shaped like
#                          wake_up_var's loop. Case A (ordinary backedge) must be
#                          REJECTED with "infinite loop detected"; case B (forward
#                          may_goto break-out guard) must VERIFY with JIT bytes.
#
# Usage:
#   tests/may-goto-loop-bound/run.sh <kernel-out> <new-result-dir> [probe.c]
#
# The kernel needs CONFIG_BPF_SYSCALL, CONFIG_BPF_JIT and CONFIG_NET (upstream
# requires NET for BPF_PROG_TEST_RUN). It does not need the eBPFOS KOperations.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
KERNEL_OUT=${1:?kernel output directory required}
RESULT=${2:?new result directory required}
PROBE=${3:-"$ROOT/tests/may-goto-loop-bound/probe_may_goto_loop.c"}
STAGE=$(mktemp -d)
trap 'rm -rf -- "$STAGE"' EXIT HUP INT TERM
mkdir "$RESULT"
mkdir -p "$STAGE/root/bin" "$STAGE/include/linux"
cp "$ROOT/kernel/include/uapi/linux/bpf.h" "$STAGE/include/linux/"
cc -Os -nostdlib -static -Wall -Wextra -Werror \
	-include "$ROOT/kernel/tools/include/nolibc/nolibc.h" -I"$STAGE/include" \
	"$PROBE" -lgcc -o "$STAGE/root/bin/probe"
cp /usr/bin/busybox "$STAGE/root/bin/"
printf '%s\n' '#!/bin/busybox sh' '/bin/probe; echo probe_exit=$?' \
	'/bin/busybox reboot -f' > "$STAGE/root/init"
chmod +x "$STAGE/root/init"
(cd "$STAGE/root" && find . -print0 | LC_ALL=C sort -z | \
	cpio --null -o --format=newc --quiet --owner=0:0) > "$STAGE/initramfs.cpio"
printf '%s\n' "qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 2048M -kernel $KERNEL_OUT/arch/x86/boot/bzImage -initrd initramfs.cpio -append console=ttyS0,115200 panic=-1 rdinit=/init -nographic -no-reboot" > "$RESULT/command.txt"
sha256sum "$PROBE" "$STAGE/root/bin/probe" "$STAGE/initramfs.cpio" \
	"$KERNEL_OUT/arch/x86/boot/bzImage" "$KERNEL_OUT/.config" > "$RESULT/identity.txt"
python3 "$ROOT/tools/kvm_guest.py" --timeout 150 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 2048M \
	-kernel "$KERNEL_OUT/arch/x86/boot/bzImage" -initrd "$STAGE/initramfs.cpio" \
	-append 'console=ttyS0,115200 panic=-1 rdinit=/init' -nographic -no-reboot \
	> "$RESULT/stdout.txt" 2> "$RESULT/stderr.txt"
grep -q '^probe_exit=0' "$RESULT/stdout.txt"
