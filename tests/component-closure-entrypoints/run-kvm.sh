#!/bin/sh
# SPDX-License-Identifier: MIT
#
# Real-KVM proof that one logical component with two entrypoints is loaded as
# two independently admitted programs, each retaining its own BPF-to-BPF
# subprogram closure and each executed by the pinned verifier/x86_64 JIT.
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output directory required}
work=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-closure-kvm.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM

clang -target bpf -D__TARGET_ARCH_x86 -O2 -g -Wall -Wextra -Werror \
	-c "$root/tests/component-closure-entrypoints/clokvm.bpf.c" \
	-o "$work/clokvm.bpf.o"
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$root/tests/component-closure-entrypoints/runner.c" \
	"$root/cmd/ebpfos-elf.c" "$root/cmd/ebpfos-package.c" \
	"$root/cmd/ebpfos-json.c" "$root/cmd/ebpfos-sha256.c" -o "$work/runner"

mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/closure"
cp /bin/busybox "$work/root/bin/"
cp "$work/runner" "$work/root/bin/runner"
cp "$work/clokvm.bpf.o" "$work/root/opt/closure/"
printf '#!/bin/busybox sh\n/bin/busybox mount -t devtmpfs devtmpfs /dev\n/bin/runner\nstatus=$?\nsync\n/bin/busybox reboot -f\nexit "$status"\n' >"$work/root/init"
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) \
	| gzip -9 >"$work/initramfs.gz"

timeout 90 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-kernel "$kernel_out/arch/x86/boot/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot
