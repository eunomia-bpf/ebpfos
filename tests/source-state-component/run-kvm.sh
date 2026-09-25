#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output required}
package=${2:?generated mutable source-state package required}
work=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-source-state-kvm.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM

for required in CONFIG_X86_IOPL_IOPERM=y CONFIG_DEVPORT=y; do
	grep -qx "$required" "$kernel_out/.config"
done
test -s "$kernel_out/arch/x86/boot/bzImage"
test -s "$package/source-state.bpf.o"
test -s "$package/state-arena.bin"
test -s "$package/source-state.generated.h"
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$package" -I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$root/tests/source-state-component/runner-kvm.c" \
	"$root/cmd/ebpfos-elf.c" "$root/cmd/ebpfos-sha256.c" -o "$work/runner"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$work/guest-debug-exit"
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/source-state"
cp /bin/busybox "$work/root/bin/"
cp "$work/runner" "$work/guest-debug-exit" "$work/root/bin/"
cp "$root/tests/source-state-component/init-kvm.sh" "$work/root/init"
chmod +x "$work/root/init"
cp "$package/source-state.bpf.o" "$package/state-arena.bin" \
	"$work/root/opt/source-state/"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) | \
	gzip -9 >"$work/initramfs.gz"
set +e
timeout 90 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$kernel_out/arch/x86/boot/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
	>"$work/console.log" 2>&1
qemu_status=$?
set -e
cat "$work/console.log"
grep -Fq 'SOURCE_STATE_REAL_KVM_PASS' "$work/console.log"
test $((qemu_status & 1)) -eq 1
guest_status=$(((qemu_status - 1) / 2))
test "$guest_status" -eq 0
printf 'SOURCE_STATE_REAL_KVM_EXIT_PASS guest_status=0 qemu_status=%s\n' \
	"$qemu_status"
