#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
BUILD=${M3_BUILD:-"$ROOT/.build/kernel-x86_64"}
RUN=${M3_RUN:-"$ROOT/results/m3-fops-absent-$(date -u +%Y%m%dT%H%M%SZ)"}
mkdir -p "$RUN/rootfs/bin" "$RUN/rootfs/dev" "$RUN/rootfs/proc" "$RUN/rootfs/sys"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
test -r /dev/kvm
cp /usr/bin/busybox "$RUN/rootfs/bin/busybox"
ln -s busybox "$RUN/rootfs/bin/sh"
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
    -I"$ROOT/kernel/include/uapi" \
    "$ROOT/experiments/modules/char/absent-lifecycle.c" \
    -o "$RUN/rootfs/bin/absent-lifecycle"
cc -O2 -static "$ROOT/experiments/e1-carrier/exit.c" -o "$RUN/rootfs/exit"
cat > "$RUN/rootfs/init" <<'INIT'
#!/bin/sh
export PATH=/bin:/sbin:/usr/bin:/usr/sbin
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t devtmpfs devtmpfs /dev
busybox mount -t tracefs tracefs /sys/kernel/tracing
uname -a
/bin/absent-lifecycle poll
poll_rc=$?
printf 'M3_FOPS_POLL_RC=%s\n' "$poll_rc"
echo 'p:m3_release eventfd_release' > /sys/kernel/tracing/kprobe_events
echo > /sys/kernel/tracing/trace
echo 1 > /sys/kernel/tracing/events/kprobes/m3_release/enable
/bin/absent-lifecycle release
release_rc=$?
echo 0 > /sys/kernel/tracing/events/kprobes/m3_release/enable
count=$(busybox grep -c 'm3_release:' /sys/kernel/tracing/trace)
printf 'M3_FOPS_RELEASE_TRACE count=%s rc=%s\n' "$count" "$release_rc"
if [ "$poll_rc" -eq 0 ] && [ "$release_rc" -eq 0 ] && [ "$count" -eq 1 ]; then
    status=0
else
    status=1
fi
printf 'M3_FOPS_ORACLE_RC=%s\n' "$status"
busybox sleep 1
/exit "$status"
INIT
chmod +x "$RUN/rootfs/init"
mknod "$RUN/rootfs/dev/console" c 5 1
(cd "$RUN/rootfs" && find . -print | cpio -o -H newc 2> "$RUN/cpio.log" | gzip -1 > "$RUN/initramfs.cpio.gz")
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host \
    -smp 4 -m 2048 -device isa-debug-exit,iobase=0xf4,iosize=0x04 \
    -kernel "$BUILD/arch/x86/boot/bzImage" -initrd "$RUN/initramfs.cpio.gz" \
    -append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot \
    > "$RUN/guest.log" 2>&1 || rc=$?
printf '%s\n' "${rc:-0}" > "$RUN/qemu-exit-code.txt"
printf 'M3_RUN=%s QEMU_RC=%s\n' "$RUN" "${rc:-0}"
test "${rc:-0}" -eq 1
grep -q '^M3_FOPS_POLL expected=4 actual=4 native_entries=1 match=1' "$RUN/guest.log"
grep -q '^M3_FOPS_RELEASE_TRACE count=1 rc=0' "$RUN/guest.log"
grep -q '^M3_FOPS_ORACLE_RC=0' "$RUN/guest.log"
