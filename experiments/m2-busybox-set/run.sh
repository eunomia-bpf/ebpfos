#!/bin/sh
# SPDX-License-Identifier: MIT
# Trace kernel function entries from init's tracefs mount through BusyBox exit.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=${1:?trace-enabled bzImage required}
run=${2:?raw result directory required}
busybox=${BUSYBOX:-/usr/bin/busybox}
buffer=${TRACE_BUF_SIZE:-32M}
mkdir -p "$run/rootfs/bin" "$run/rootfs/proc" "$run/rootfs/sys" "$run/rootfs/dev"
cp "$busybox" "$run/rootfs/bin/busybox"
ln -sf busybox "$run/rootfs/bin/sh"
printf '%s\n' 'hello from the initramfs' > "$run/rootfs/hello"
cat > "$run/rootfs/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
if ! /bin/busybox mount -t tracefs tracefs /sys/kernel/tracing; then
    echo TRACEFS_MOUNT_FAIL
    /bin/busybox reboot -f
fi
echo 0 > /sys/kernel/tracing/tracing_on
echo function > /sys/kernel/tracing/current_tracer
echo > /sys/kernel/tracing/trace
echo 1 > /sys/kernel/tracing/tracing_on
echo "TRACE_TRACER $(/bin/busybox cat /sys/kernel/tracing/current_tracer)"
echo "TRACE_ON $(/bin/busybox cat /sys/kernel/tracing/tracing_on)"
/bin/busybox --install -s /bin
mount -t devtmpfs dev /dev 2>/dev/null
echo BUSYBOX_BOOT_OK
busybox sh -c 'echo EBPFOS | cat; cat /hello'
echo BUSYBOX_TEST_DONE
echo 0 > /sys/kernel/tracing/tracing_on
echo 0 > /proc/sys/kernel/printk
echo sym-addr > /sys/kernel/tracing/trace_options
echo TRACE_STATS_BEGIN
for stat in /sys/kernel/tracing/per_cpu/cpu*/stats; do
    echo "TRACE_STATS_FILE $stat"
    cat "$stat"
done
echo TRACE_STATS_END
echo TRACE_DATA_BEGIN
cat /sys/kernel/tracing/trace | gzip -1 | base64
echo TRACE_DATA_END
# Drain the serial tail before force reboot; otherwise gzip/end markers vanish.
sleep 5
reboot -f
INIT
chmod +x "$run/rootfs/init"
test -e "$run/rootfs/dev/console" || mknod "$run/rootfs/dev/console" c 5 1
test -e "$run/rootfs/dev/null" || mknod "$run/rootfs/dev/null" c 1 3
(cd "$run/rootfs" && find . -print | cpio -o -H newc 2> "$run/cpio.log" | gzip -1 > "$run/initramfs.cpio.gz")
sha256sum "$image" > "$run/image.sha256"
set +e
python3 "$root/tools/kvm_guest/__init__.py" --timeout 900 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m "${UNIFIED_GUEST_MEMORY:-3G}" \
    -nographic -no-reboot -kernel "$image" -initrd "$run/initramfs.cpio.gz" \
    -append "console=ttyS0 panic=-1 quiet nokaslr trace_options=sym-addr trace_buf_size=$buffer" \
    > "$run/console.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$run/qemu-exit.txt"
grep -q BUSYBOX_TEST_DONE "$run/console.log"
grep -q '^TRACE_DATA_END' "$run/console.log"
rm -rf "$run/rootfs"
rm -f "$run/initramfs.cpio.gz"
echo "BUSYBOX_TRACE_PASS $run"
