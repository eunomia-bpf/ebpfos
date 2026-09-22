#!/bin/sh
# SPDX-License-Identifier: MIT
#
# Real-KVM proof for one logical component with several entrypoints:
#
#   default   each entrypoint is loaded as its own independently admitted
#             program that retains its own BPF-to-BPF subprogram closure, and
#             typed calls route by method id to the entrypoint serving them;
#   package   every entrypoint of the package is prepared together, bound to
#             the manifest, published with one atomic epoch switch, and a
#             failing stage retains the old epoch and closes every prepared FD.
#
# Both modes use the pinned kernel's real verifier and x86_64 JIT.
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output directory required}
mode=${2:-default}
work=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-closure-kvm.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM

clang -target bpf -D__TARGET_ARCH_x86 -O2 -g -Wall -Wextra -Werror \
	-c "$root/tests/component-closure-entrypoints/clokvm.bpf.c" \
	-o "$work/clokvm.bpf.o"
python3 "$root/tests/component-closure-entrypoints/build-continuation-manifest.py" \
	"$work/clokvm.bpf.o" "$work/continuation.bin"
source="$root/tests/component-closure-entrypoints/runner.c"
if [ "$mode" = package ]; then
	source="$root/tests/component-closure-entrypoints/runner-package.c"
fi
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$source" \
	"$root/cmd/ebpfos-elf.c" "$root/cmd/ebpfos-package.c" \
	"$root/cmd/ebpfos-json.c" "$root/cmd/ebpfos-sha256.c" -o "$work/runner"

mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/closure"
cp /bin/busybox "$work/root/bin/"
cp "$work/runner" "$work/root/bin/runner"
cp "$work/clokvm.bpf.o" "$work/root/opt/closure/"
cp "$work/continuation.bin" "$work/root/opt/closure/"
printf '#!/bin/busybox sh\n/bin/busybox mount -t devtmpfs devtmpfs /dev\n/bin/runner\nstatus=$?\nsync\n/bin/busybox reboot -f\nexit "$status"\n' >"$work/root/init"
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) \
	| gzip -9 >"$work/initramfs.gz"

timeout 90 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-kernel "$kernel_out/arch/x86/boot/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot
