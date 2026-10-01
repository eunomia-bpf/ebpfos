#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
BUILD=${M3_BUILD:-"$ROOT/.build/m3-nullblk-x86_64"}
RUN=${M3_RUN:-"$ROOT/results/m3-hpet-live-$(date -u +%Y%m%dT%H%M%SZ)"}
mkdir -p "$RUN/rootfs/bin" "$RUN/rootfs/dev" "$RUN/rootfs/proc" "$RUN/rootfs/sys"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
test -r /dev/kvm
python3 "$ROOT/tools/componentizer/context/build_irq_event.py" \
    "$ROOT/experiments/modules/restricted/hpet.json" \
    --build "$BUILD" --out "$RUN/irq" > "$RUN/provider-build.log" 2>&1
# Kbuild does not track a pass configuration as a dependency.
python3 -c 'from pathlib import Path; import sys; Path(sys.argv[1]).unlink(missing_ok=True)' \
    "$BUILD/drivers/char/hpet.o"
EBPFOS_RESTRICTED_IRQ_ROUTE_CONFIG="$RUN/irq/route.tsv" \
    make -C "$ROOT/kernel" O="$BUILD" LLVM=1 -j6 \
    KCFLAGS="-fpass-plugin=$RUN/irq/irq-route-pass.so" bzImage \
    > "$RUN/image-build.log" 2>&1
grep -q 'ebpfos restricted IRQ route: hpet_interrupt registrations=1' \
    "$RUN/image-build.log"
clang --target=bpf -O2 -g0 -c \
    "$ROOT/experiments/modules/restricted/hpet-fault.bpf.c" \
    -o "$RUN/fault.bpf.o"
cc -O2 -static -Wall -Wextra -D__EXPORTED_HEADERS__ \
    -idirafter "$ROOT/kernel/include/uapi" \
    -I"$BUILD/tools/bpf/resolve_btfids/libbpf/include" \
    "$ROOT/experiments/modules/restricted/hpet-oracle.c" \
    "$ROOT/kernel/tools/bpf/bpftool/libbpf/libbpf.a" -lelf -lz -lzstd \
    -o "$RUN/oracle"
cc -O2 -static "$ROOT/experiments/e1-carrier/exit.c" -o "$RUN/exit"
cp /usr/bin/busybox "$RUN/rootfs/bin/busybox"
cp "$RUN/oracle" "$RUN/rootfs/bin/oracle"
cp "$RUN/exit" "$RUN/rootfs/exit"
cp "$RUN/irq/restricted.bpf.o" "$RUN/rootfs/source.bpf.o"
cp "$RUN/fault.bpf.o" "$RUN/rootfs/"
ln -sf busybox "$RUN/rootfs/bin/sh"
cat > "$RUN/rootfs/init" <<'INIT'
#!/bin/sh
export PATH=/bin
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t devtmpfs devtmpfs /dev
/bin/oracle
status=$?
printf 'M3_HPET_GUEST_RC=%s\n' "$status"
/exit "$status"
INIT
chmod +x "$RUN/rootfs/init"
if [ ! -e "$RUN/rootfs/dev/console" ]; then
    mknod "$RUN/rootfs/dev/console" c 5 1
fi
(cd "$RUN/rootfs" && find . -print | cpio -o -H newc \
    2> "$RUN/cpio.log" | gzip -1 > "$RUN/initramfs.cpio.gz")
set +e
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host \
    -smp 4 -m 2048 -device isa-debug-exit,iobase=0xf4,iosize=0x04 \
    -kernel "$BUILD/arch/x86/boot/bzImage" \
    -initrd "$RUN/initramfs.cpio.gz" \
    -append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot \
    > "$RUN/guest.log" 2>&1
result=$?
set -e
printf 'qemu_rc=%s raw=%s\n' "$result" "$RUN/guest.log"
test "$result" -eq 1
grep -q '^M3_HPET_PASS' "$RUN/guest.log"
grep -q '^M3_HPET_GUEST_RC=0' "$RUN/guest.log"
