#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
BUILD=${M3_BUILD:-"$ROOT/.build/m3-vq-rng-x86_64"}
RUN=${M3_RUN:-"$ROOT/results/m3-vq-control-live-$(date -u +%Y%m%dT%H%M%SZ)"}
PROVIDER=${M3_PROVIDER:-"$ROOT/results/m3-vq-control-20261001/provider/restricted.bpf.o"}
ORACLE_FLAG=
if [ "${M3_CONFIG_ROUTE:-0}" = 1 ]; then
    ORACLE_FLAG=-DM3_CONFIG_ROUTE
fi
mkdir -p "$RUN/rootfs/bin" "$RUN/rootfs/dev" "$RUN/rootfs/proc" "$RUN/rootfs/sys"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
test -r /dev/kvm
test -r "$BUILD/arch/x86/boot/bzImage"
clang --target=bpf -O2 -g0 -c \
    "$ROOT/experiments/modules/restricted/hpet-fault.bpf.c" \
    -o "$RUN/fault.bpf.o"
cc -O2 -static -Wall -Wextra -D__EXPORTED_HEADERS__ $ORACLE_FLAG \
    -idirafter "$ROOT/kernel/include/uapi" \
    -I"$BUILD/tools/bpf/resolve_btfids/libbpf/include" \
    "$ROOT/experiments/modules/restricted/virtio-control-oracle.c" \
    "$ROOT/kernel/tools/bpf/bpftool/libbpf/libbpf.a" -lelf -lz -lzstd \
    -o "$RUN/oracle"
cc -O2 -static "$ROOT/experiments/e1-carrier/exit.c" -o "$RUN/exit"
cp /usr/bin/busybox "$RUN/rootfs/bin/busybox"
cp "$RUN/oracle" "$RUN/rootfs/bin/oracle"
cp "$RUN/exit" "$RUN/rootfs/exit"
cp "$RUN/fault.bpf.o" "$RUN/rootfs/fault.bpf.o"
cp "$PROVIDER" "$RUN/rootfs/source.bpf.o"
ln -sf busybox "$RUN/rootfs/bin/sh"
cat > "$RUN/rootfs/init" <<'INIT'
#!/bin/sh
export PATH=/bin
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t devtmpfs devtmpfs /dev
/bin/oracle
status=$?
printf 'M3_CONTROL_GUEST_RC=%s\n' "$status"
sleep 1
/exit "$status"
INIT
chmod +x "$RUN/rootfs/init"
mknod "$RUN/rootfs/dev/console" c 5 1
(cd "$RUN/rootfs" && find . -print | cpio -o -H newc \
    2> "$RUN/cpio.log" | gzip -1 > "$RUN/initramfs.cpio.gz")
set +e
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host \
    -smp 2 -m 2048 -device isa-debug-exit,iobase=0xf4,iosize=0x04 \
    -device virtio-serial-pci,id=virtser0 \
    -chardev null,id=base -device virtserialport,chardev=base,name=m3-base \
    -chardev null,id=hot0 -chardev null,id=hot1 \
    -chardev null,id=hot2 -chardev null,id=hot3 \
    -qmp unix:"$RUN/qmp.sock",server=on,wait=off \
    -kernel "$BUILD/arch/x86/boot/bzImage" \
    -initrd "$RUN/initramfs.cpio.gz" \
    -append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot \
    > "$RUN/guest.log" 2>&1 &
qemu=$!
python3 "$ROOT/experiments/modules/restricted/control-hotplug.py" \
    "$RUN/qmp.sock" "$RUN/guest.log" > "$RUN/hotplug.log" 2>&1
hotplug=$?
wait "$qemu"
result=$?
set -e
printf 'qemu_rc=%s hotplug_rc=%s raw=%s\n' "$result" "$hotplug" "$RUN/guest.log"
test "$result" -eq 1
test "$hotplug" -eq 0
grep -q '^M3_CONTROL_PASS' "$RUN/guest.log"
grep -q '^M3_CONTROL_GUEST_RC=0' "$RUN/guest.log"
