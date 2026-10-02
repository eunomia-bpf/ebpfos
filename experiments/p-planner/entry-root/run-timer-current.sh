#!/bin/sh
# Replay a built timer-root object on the current four-vCPU KVM image.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
out=${1:?build output directory required}
out=$(CDPATH='' cd -- "$out" && pwd)
base="$root/results/p-funcinfo-current-20261002"
cp -a "$base/rootfs" "$out/rootfs"
cp "$out/root.o" "$out/rootfs/objects/p_timer.o"
printf 'p_timer\n' > "$out/rootfs/cases"
(cd "$out/rootfs" && find . -print | cpio -o -H newc \
  2> "$out/cpio.log" | gzip -1 > "$out/initramfs.cpio.gz")
sha256sum "$base/bzImage" > "$out/kernel-image.sha256"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host \
  -smp 4 -m 2048 -device isa-debug-exit,iobase=0xf4,iosize=0x04 \
  -kernel "$base/bzImage" -initrd "$out/initramfs.cpio.gz" \
  -append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot \
  > "$out/guest.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$out/qemu-exit-code.txt"
test "$rc" -eq 1
grep -q 'F_GUEST_END' "$out/guest.log"
