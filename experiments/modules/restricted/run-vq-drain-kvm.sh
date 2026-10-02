#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
BUILD=${M3_BUILD:-"$ROOT/.build/m3-vq-rng-x86_64"}
RUN=${M3_RUN:-"$ROOT/results/m3-vq-drain-live-$(date -u +%Y%m%dT%H%M%SZ)"}
PROVIDER=${M3_PROVIDER:-"$ROOT/results/m3-vq-drain-20261002/build/restricted.bpf.o"}
mkdir -p "$RUN/rootfs/bin" "$RUN/rootfs/dev"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
test -r /dev/kvm
test -r "$BUILD/arch/x86/boot/bzImage"
clang --target=bpf -O2 -g0 -c \
    "$ROOT/experiments/modules/restricted/hpet-fault.bpf.c" \
    -o "$RUN/fault.bpf.o"
cc -O2 -static -Wall -Wextra -D__EXPORTED_HEADERS__ \
    -idirafter "$ROOT/kernel/include/uapi" \
    -I"$BUILD/tools/bpf/resolve_btfids/libbpf/include" \
    "$ROOT/experiments/modules/restricted/virtio-scsi-control-drain-oracle.c" \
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
printf 'M3_SCSI_GUEST_RC=%s\n' "$status"
/exit "$status"
INIT
chmod +x "$RUN/rootfs/init"
mknod "$RUN/rootfs/dev/console" c 5 1
(cd "$RUN/rootfs" && find . -print | cpio -o -H newc \
    2> "$RUN/cpio.log" | gzip -1 > "$RUN/initramfs.cpio.gz")
truncate -s 64M "$RUN/scsi.img"
set +e
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host \
    -smp 2 -m 2048 -device isa-debug-exit,iobase=0xf4,iosize=0x04 \
    -device virtio-scsi-pci,id=scsi0 \
    -drive file="$RUN/scsi.img",if=none,format=raw,id=disk0 \
    -device scsi-hd,drive=disk0,bus=scsi0.0 \
    -kernel "$BUILD/arch/x86/boot/bzImage" \
    -initrd "$RUN/initramfs.cpio.gz" \
    -append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot \
    > "$RUN/guest.log" 2>&1
result=$?
set -e
printf 'qemu_rc=%s raw=%s\n' "$result" "$RUN/guest.log"
test "$result" -eq 1
grep -q '^M3_SCSI_PASS' "$RUN/guest.log"
grep -q '^M3_SCSI_GUEST_RC=0' "$RUN/guest.log"
