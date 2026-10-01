#!/bin/sh
# SPDX-License-Identifier: GPL-2.0
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
RUN=${Z_RUN:-"$ROOT/results/z-route-kvm-$(date -u +%Y%m%dT%H%M%SZ)"}
IMAGE=${Z_IMAGE:-"$ROOT/results/z-usercopy-kbuild-20261001/build/arch/x86/boot/bzImage"}
mkdir -p "$RUN/rootfs/bin" "$RUN/rootfs/dev" "$RUN/rootfs/proc"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
gcc -O2 -Wall -Wextra -static -o "$RUN/rootfs/route-eventfd" \
  "$ROOT/experiments/z-componentizer/route-eventfd.c"
gcc -O2 -static -o "$RUN/rootfs/z-exit" "$ROOT/experiments/e1-carrier/exit.c"
cp /usr/bin/busybox "$RUN/rootfs/bin/busybox"
ln -s busybox "$RUN/rootfs/bin/sh"
cat > "$RUN/rootfs/init" <<'INIT'
#!/bin/sh
export PATH=/bin:/usr/bin
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t devtmpfs devtmpfs /dev
printf 'Z_ROUTE_GUEST_BEGIN\n'
/bin/busybox uname -a
/route-eventfd
printf 'Z_ROUTE_TEST_RC %s\n' "$?"
printf 'Z_ROUTE_GUEST_END\n'
/z-exit
INIT
chmod +x "$RUN/rootfs/init"
mknod "$RUN/rootfs/dev/console" c 5 1
(cd "$RUN/rootfs" && find . -print | cpio -o -H newc 2> "$RUN/cpio.log" | gzip -1 > "$RUN/initramfs.cpio.gz")
set +e
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2048 \
  -device isa-debug-exit,iobase=0xf4,iosize=0x04 -kernel "$IMAGE" \
  -initrd "$RUN/initramfs.cpio.gz" -append 'console=ttyS0 init=/init panic=-1' \
  -nographic -no-reboot > "$RUN/guest.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$RUN/qemu-exit-code.txt"
printf 'Z_RUN=%s QEMU_RC=%s\n' "$RUN" "$rc"
test "$rc" -eq 1
grep -q '^Z_EVENTFD_ROUTE_LINUX_PASS' "$RUN/guest.log"
