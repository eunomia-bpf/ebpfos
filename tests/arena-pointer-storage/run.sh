#!/bin/sh
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
KERNEL_OUT=${1:?compiler kernel output required}
RESULT=${2:?new result directory required}
STAGE=$(mktemp -d)
trap 'rm -rf -- "$STAGE"' EXIT HUP INT TERM
mkdir "$RESULT"
mkdir -p "$STAGE/root/bin" "$STAGE/include/linux"
cp "$ROOT/kernel/include/uapi/linux/bpf.h" "$STAGE/include/linux/"
cc -Os -nostdlib -static -Wall -Wextra -Werror -include "$ROOT/kernel/tools/include/nolibc/nolibc.h" -I"$STAGE/include" "${PROBE_SOURCE:-$ROOT/tests/arena-pointer-storage/probe.c}" -lgcc -o "$STAGE/root/bin/probe"
cp /usr/bin/busybox "${BPF_OPERATION:?path ending operation.bin required}" "$STAGE/root/bin/"
printf '%s\n' '#!/bin/busybox sh' '/bin/probe /bin/operation.bin; echo probe_exit=$?' '/bin/busybox reboot -f' > "$STAGE/root/init"
chmod +x "$STAGE/root/init"
(cd "$STAGE/root" && find . -print0 | LC_ALL=C sort -z | cpio --null -o --format=newc --quiet --owner=0:0) > "$STAGE/initramfs.cpio"
sha256sum "$BPF_OPERATION" "$ROOT/tests/arena-pointer-storage/operation.bpf.c" "${PROBE_SOURCE:-$ROOT/tests/arena-pointer-storage/probe.c}" "$STAGE/root/bin/probe" "$STAGE/initramfs.cpio" "$KERNEL_OUT/arch/x86/boot/bzImage" "$KERNEL_OUT/.config" > "$RESULT/identity.txt"
printf '%s\n' "qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 2048M -kernel $KERNEL_OUT/arch/x86/boot/bzImage -initrd initramfs.cpio -append console=ttyS0,115200\ panic=-1\ rdinit=/init -nographic -no-reboot" > "$RESULT/command.txt"
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 2048M -kernel "$KERNEL_OUT/arch/x86/boot/bzImage" -initrd "$STAGE/initramfs.cpio" -append 'console=ttyS0,115200 panic=-1 rdinit=/init' -nographic -no-reboot > "$RESULT/stdout.txt" 2> "$RESULT/stderr.txt"
grep -q "^${EXPECTED_MARKER:-ARENA_POINTER_STORAGE_EXECUTION_PASS}" "$RESULT/stdout.txt"
grep -q '^probe_exit=0' "$RESULT/stdout.txt"
