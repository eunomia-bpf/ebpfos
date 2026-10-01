#!/bin/sh
# SPDX-License-Identifier: MIT
# Native-module workload baseline; no component cutover is performed here.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
RUN=${M2_RUN:-"$ROOT/results/m2-native-$(date -u +%Y%m%dT%H%M%SZ)"}
IMAGE=${M2_IMAGE:-"$ROOT/.build/kernel-x86_64/arch/x86/boot/bzImage"}
BUILD=${M2_BUILD:-"$ROOT/.build/kernel-x86_64"}
MODULE_BUILD=${M2_MODULE_BUILD:-$BUILD}
mkdir -p "$RUN/rootfs/bin" "$RUN/rootfs/sbin" "$RUN/rootfs/dev" \
    "$RUN/rootfs/proc" "$RUN/rootfs/sys" "$RUN/rootfs/run/netns"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
cp /usr/bin/busybox "$RUN/rootfs/bin/busybox"
ln -s busybox "$RUN/rootfs/bin/sh"
cp /usr/sbin/ip "$RUN/rootfs/sbin/ip"
if [ -n "${M2_EXTRA_BIN:-}" ]; then cp "$M2_EXTRA_BIN" "$RUN/rootfs/bin/route-control"; fi
if [ -n "${M2_EXTRA_TREE:-}" ]; then cp -a "$M2_EXTRA_TREE"/. "$RUN/rootfs"/; fi
cp "$MODULE_BUILD/drivers/net/dummy.ko" "$RUN/rootfs/dummy.ko"
cp "$MODULE_BUILD/drivers/net/veth.ko" "$RUN/rootfs/veth.ko"
# A stale module/vmlinux BTF mismatch was observed in native-kvm-2. Keep the
# raw module BTF by default; retain the diagnostic workaround for comparison.
if [ "${M2_STRIP_BTF:-0}" = 1 ]; then
    objcopy --remove-section .BTF "$RUN/rootfs/dummy.ko"
    objcopy --remove-section .BTF "$RUN/rootfs/veth.ko"
fi
gcc -O2 -static -o "$RUN/rootfs/exit" "$ROOT/experiments/e1-carrier/exit.c"
ldd /usr/sbin/ip | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
    mkdir -p "$RUN/rootfs$(dirname "$lib")"
    cp -L "$lib" "$RUN/rootfs$lib"
done
cat > "$RUN/rootfs/init" <<'INIT'
#!/bin/sh
export PATH=/bin:/sbin:/usr/bin:/usr/sbin
ip() { /sbin/ip "$@"; }
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t tmpfs tmpfs /run
mkdir -p /run/netns
printf 'M2_NATIVE_BEGIN\n'
uname -a
busybox insmod /dummy.ko
printf 'DUMMY_INSMOD_RC=%s\n' "$?"
ip link set dummy0 up
ip addr add 192.0.2.1/24 dev dummy0
ip route add 198.51.100.0/24 dev dummy0
ip -s link show dummy0
busybox ping -I dummy0 -c 5 -W 1 198.51.100.2
printf 'DUMMY_PING_RC=%s\n' "$?"
ip -s link show dummy0
printf 'DUMMY_TX_PACKETS=%s\n' "$(cat /sys/class/net/dummy0/statistics/tx_packets)"
busybox insmod /veth.ko
printf 'VETH_INSMOD_RC=%s\n' "$?"
ip netns add left
printf 'LEFT_NETNS_RC=%s\n' "$?"
ip netns add right
printf 'RIGHT_NETNS_RC=%s\n' "$?"
ip link add ve0 type veth peer name ve1
printf 'VETH_CREATE_RC=%s\n' "$?"
ip link set ve0 netns left
ip link set ve1 netns right
ip -n left addr add 10.18.0.1/24 dev ve0
ip -n right addr add 10.18.0.2/24 dev ve1
ip -n left link set lo up
ip -n right link set lo up
ip -n left link set ve0 up
ip -n right link set ve1 up
ip netns exec left busybox ping -c 10 -W 1 10.18.0.2
printf 'VETH_PING_RC=%s\n' "$?"
ip -n left -s link show ve0
ip -n right -s link show ve1
printf 'M2_NATIVE_END\n'
/exit
INIT
chmod +x "$RUN/rootfs/init"
if [ -n "${M2_INIT_SCRIPT:-}" ]; then
    cp "$M2_INIT_SCRIPT" "$RUN/rootfs/init"
    chmod +x "$RUN/rootfs/init"
fi
mknod "$RUN/rootfs/dev/console" c 5 1
mknod "$RUN/rootfs/dev/null" c 1 3
(cd "$RUN/rootfs" && find . -print | cpio -o -H newc 2> "$RUN/cpio.log" | gzip -1 > "$RUN/initramfs.cpio.gz")
printf 'image=%s\nbuild=%s\nrun=%s\n' "$IMAGE" "$BUILD" "$RUN" > "$RUN/command.txt"
set +e
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2048 \
    -device isa-debug-exit,iobase=0xf4,iosize=0x04 -kernel "$IMAGE" \
    -initrd "$RUN/initramfs.cpio.gz" -append 'console=ttyS0 init=/init panic=-1' \
    -nographic -no-reboot > "$RUN/guest.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$RUN/qemu-exit-code.txt"
printf 'M2_RUN=%s QEMU_RC=%s\n' "$RUN" "$rc"
test "$rc" -eq 1
if [ "${M2_ASSERT_NATIVE:-1}" = 0 ]; then exit 0; fi
grep -q '^M2_NATIVE_END' "$RUN/guest.log"
grep -q '^DUMMY_INSMOD_RC=0' "$RUN/guest.log"
grep -q '^DUMMY_TX_PACKETS=5' "$RUN/guest.log"
grep -q '^VETH_INSMOD_RC=0' "$RUN/guest.log"
grep -q '^VETH_CREATE_RC=0' "$RUN/guest.log"
grep -q '^VETH_PING_RC=0' "$RUN/guest.log"
