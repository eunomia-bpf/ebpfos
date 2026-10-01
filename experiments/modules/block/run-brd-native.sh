#!/bin/sh
# SPDX-License-Identifier: MIT
# Native brd baseline in the pinned 4-vCPU KVM kernel.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
out="$root/.build/kernel-x86_64"
run=${M1_RUN:-"$root/results/m1-native-$(date -u +%Y%m%dT%H%M%SZ)"}
mkdir -p "$run/root/bin" "$run/root/dev" "$run/root/proc" "$run/root/sys" "$run/root/tmp"
cp /usr/bin/busybox "$run/root/bin/busybox"
cp "$out/drivers/block/brd.ko" "$run/root/brd.ko"
if [ "${M1_TEST:-native}" = route ]; then
  cc -O2 -static -pthread -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
    -I"$root/kernel/include/uapi" \
    -o "$run/root/route-test" "$root/experiments/modules/block/route-native-test.c"
fi
cc -O2 -static -o "$run/root/guest-debug-exit" \
  "$root/tests/component-call-execution/guest-debug-exit.c"
cat >"$run/root/init" <<'INIT'
#!/bin/busybox sh
export PATH=/bin
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev
echo M1_GUEST_BEGIN
/bin/busybox uname -a
/bin/busybox insmod /brd.ko
status=$?
if [ "$status" -eq 0 ]; then
  [ -b /dev/ram0 ] || /bin/busybox mknod /dev/ram0 b 1 0
  if [ -x /route-test ]; then
    /route-test
    status=$?
  elif /bin/busybox dd if=/dev/urandom of=/tmp/input bs=4096 count=256 2>/dev/null &&
     /bin/busybox dd if=/tmp/input of=/dev/ram0 bs=4096 conv=fsync 2>/dev/null &&
     /bin/busybox dd if=/dev/ram0 of=/tmp/output bs=4096 count=256 2>/dev/null; then
    /bin/busybox sha256sum /tmp/input /tmp/output
    /bin/busybox cmp /tmp/input /tmp/output
    status=$?
  else
    status=1
  fi
fi
echo "M1_NATIVE_RC $status"
echo M1_GUEST_END
/guest-debug-exit "$status"
INIT
chmod +x "$run/root/init"
mknod "$run/root/dev/console" c 5 1
(cd "$run/root" && find . -print0 | cpio --null -o --format=newc) \
  2>"$run/cpio.log" | gzip -1 >"$run/initramfs.gz"
{
  printf 'source_commit=%s\n' "$(git -C "$root" rev-parse HEAD)"
  printf 'kernel_commit=%s\n' "$(git -C "$root/kernel" rev-parse HEAD)"
  sha256sum "$out/arch/x86/boot/bzImage" "$out/drivers/block/brd.ko"
  printf 'cpus=4 ram_mib=1024\n'
} >"$run/provenance.txt"
set +e
timeout 90 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
  -device isa-debug-exit,iobase=0xf4,iosize=0x01 \
  -kernel "$out/arch/x86/boot/bzImage" -initrd "$run/initramfs.gz" \
  -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
  >"$run/guest.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" >"$run/qemu.exit"
printf 'run=%s qemu_exit=%s\n' "$run" "$status"
test "$status" -eq 1
grep -q '^M1_NATIVE_RC 0' "$run/guest.log"
