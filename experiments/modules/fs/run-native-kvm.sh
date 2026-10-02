#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
RUN=${M3_RUN:-"$ROOT/results/m3-fs-native-$(date -u +%Y%m%dT%H%M%SZ)"}
BUILD=${M3_BUILD:-"$ROOT/.build/kernel-x86_64"}
mkdir -p "$RUN/rootfs/bin" "$RUN/rootfs/dev" "$RUN/rootfs/proc" \
    "$RUN/rootfs/sys" "$RUN/rootfs/mnt/ramfs"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
test -r /dev/kvm
nice -n 10 make -C "$ROOT/kernel" O="$BUILD" headers_install \
    INSTALL_HDR_PATH="$RUN/headers" > "$RUN/headers.log" 2>&1
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
    -I"$RUN/headers/include" "$ROOT/experiments/modules/fs/oracle.c" \
    -o "$RUN/rootfs/bin/m3-fs-oracle"
cc -O2 -static "$ROOT/experiments/e1-carrier/exit.c" -o "$RUN/rootfs/exit"
cp /usr/bin/busybox "$RUN/rootfs/bin/busybox"
ln -s busybox "$RUN/rootfs/bin/sh"
if [ "${M3_TRACE_PAGECACHE:-0}" = 1 ]; then
    cp "$ROOT/experiments/modules/fs/pagecache-trace.sh" \
        "$RUN/rootfs/bin/m3-pagecache-trace"
fi
cat > "$RUN/rootfs/init" <<'INIT'
#!/bin/sh
export PATH=/bin:/sbin:/usr/bin:/usr/sbin
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t devtmpfs devtmpfs /dev
busybox mount -t ramfs ramfs /mnt/ramfs
printf 'M3_RAMFS_NATIVE_BEGIN\n'
uname -a
status=0
if [ -x /bin/m3-pagecache-trace ]; then
    /bin/m3-pagecache-trace start || status=$?
fi
if [ "$status" -eq 0 ]; then
    /bin/m3-fs-oracle
    status=$?
fi
if [ -x /bin/m3-pagecache-trace ]; then
    /bin/m3-pagecache-trace stop || status=$?
fi
printf 'M3_RAMFS_ORACLE_RC=%s\n' "$status"
busybox sleep 1
/exit "$status"
INIT
chmod +x "$RUN/rootfs/init"
mknod "$RUN/rootfs/dev/console" c 5 1
(cd "$RUN/rootfs" && find . -print | cpio -o -H newc 2> "$RUN/cpio.log" | gzip -1 > "$RUN/initramfs.cpio.gz")
printf 'image=%s\nbuild=%s\n' "$BUILD/arch/x86/boot/bzImage" "$BUILD" > "$RUN/command.txt"
set +e
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2048 \
    -device isa-debug-exit,iobase=0xf4,iosize=0x04 \
    -kernel "$BUILD/arch/x86/boot/bzImage" -initrd "$RUN/initramfs.cpio.gz" \
    -append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot \
    > "$RUN/guest.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$RUN/qemu-exit-code.txt"
printf 'M3_RUN=%s QEMU_RC=%s\n' "$RUN" "$rc"
test "$rc" -eq 1
grep -q '^M3_RAMFS_NATIVE_PASS' "$RUN/guest.log"
grep -q '^M3_RAMFS_ORACLE_RC=0' "$RUN/guest.log"
if [ "${M3_TRACE_PAGECACHE:-0}" = 1 ]; then
    grep -q '^M3_PAGECACHE_TRACE_BEGIN' "$RUN/guest.log"
    grep -q '^M3_PAGECACHE_TRACE_END' "$RUN/guest.log"
    grep -q 'm3_generic_file_read_iter:' "$RUN/guest.log"
    grep -q 'm3_generic_file_write_iter:' "$RUN/guest.log"
fi
