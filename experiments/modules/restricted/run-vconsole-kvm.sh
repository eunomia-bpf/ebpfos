#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
BUILD=${M3_BUILD:-"$ROOT/.build/m3-nullblk-x86_64"}
RUN=${M3_RUN:-"$ROOT/results/m3-vconsole-live-$(date -u +%Y%m%dT%H%M%SZ)"}
mkdir -p "$RUN/rootfs/bin" "$RUN/rootfs/dev" "$RUN/rootfs/proc" "$RUN/rootfs/sys"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
test -r /dev/kvm
python3 "$ROOT/tools/componentizer/context/build_vq_event.py" \
    "$ROOT/experiments/modules/restricted/virtio-console.json" \
    --build "$BUILD" --out "$RUN/vq" > "$RUN/vq-build.log" 2>&1
python3 "$ROOT/tools/componentizer/context/build_irq_event.py" \
    "$ROOT/experiments/modules/restricted/hpet.json" \
    --build "$BUILD" --out "$RUN/hpet" > "$RUN/hpet-build.log" 2>&1
# Kbuild does not track LLVM pass configuration as a source dependency.
python3 -c 'from pathlib import Path; import sys; [Path(p).unlink(missing_ok=True) for p in sys.argv[1:]]' \
    "$BUILD/drivers/char/virtio_console.o" "$BUILD/drivers/char/hpet.o"
EBPFOS_RESTRICTED_VQ_ROUTE_CONFIG="$RUN/vq/route.tsv" \
EBPFOS_RESTRICTED_IRQ_ROUTE_CONFIG="$RUN/hpet/route.tsv" \
    make -C "$ROOT/kernel" O="$BUILD" LLVM=1 -j6 \
    KCFLAGS="-fpass-plugin=$RUN/vq/vq-route-pass.so -fpass-plugin=$RUN/hpet/irq-route-pass.so" \
    bzImage > "$RUN/image-build.log" 2>&1
grep -q 'ebpfos restricted virtqueue route: out_intr registrations=2' \
    "$RUN/image-build.log"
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
    -o "$RUN/hpet-oracle"
cc -O2 -static -Wall -Wextra -D__EXPORTED_HEADERS__ \
    -idirafter "$ROOT/kernel/include/uapi" \
    -I"$BUILD/tools/bpf/resolve_btfids/libbpf/include" \
    "$ROOT/experiments/modules/restricted/virtio-console-oracle.c" \
    "$ROOT/kernel/tools/bpf/bpftool/libbpf/libbpf.a" -lelf -lz -lzstd \
    -o "$RUN/vconsole-oracle"
cc -O2 -static "$ROOT/experiments/e1-carrier/exit.c" -o "$RUN/exit"
cp /usr/bin/busybox "$RUN/rootfs/bin/busybox"
cp "$RUN/hpet-oracle" "$RUN/rootfs/bin/hpet-oracle"
cp "$RUN/vconsole-oracle" "$RUN/rootfs/bin/vconsole-oracle"
cp "$RUN/exit" "$RUN/rootfs/exit"
cp "$RUN/fault.bpf.o" "$RUN/rootfs/"
cp "$RUN/hpet/restricted.bpf.o" "$RUN/rootfs/hpet-source.bpf.o"
cp "$RUN/vq/restricted.bpf.o" "$RUN/rootfs/vconsole-source.bpf.o"
ln -sf busybox "$RUN/rootfs/bin/sh"
cat > "$RUN/rootfs/init" <<'INIT'
#!/bin/sh
export PATH=/bin
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t devtmpfs devtmpfs /dev
busybox cp /hpet-source.bpf.o /source.bpf.o
/bin/hpet-oracle
hpet_result=$?
busybox cp /vconsole-source.bpf.o /source.bpf.o
/bin/vconsole-oracle
vq_result=$?
printf 'M3_VQ_HPET_GUEST_RC=%s VQ_RC=%s\n' "$hpet_result" "$vq_result"
if [ "$hpet_result" -eq 0 ] && [ "$vq_result" -eq 0 ]; then
    printf 'M3_VQ_BOTH_PASS\n'
    /exit 0
fi
/exit 1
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
    -device virtio-serial-pci \
    -chardev file,id=port0,path="$RUN/host-out" \
    -device virtserialport,chardev=port0,name=m3 \
    -kernel "$BUILD/arch/x86/boot/bzImage" \
    -initrd "$RUN/initramfs.cpio.gz" \
    -append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot \
    > "$RUN/guest.log" 2>&1
result=$?
set -e
printf 'qemu_rc=%s raw=%s\n' "$result" "$RUN/guest.log"
test "$result" -eq 1
grep -q '^M3_VQ_BOTH_PASS' "$RUN/guest.log"
grep -q '^M3_VQ_HPET_GUEST_RC=0 VQ_RC=0' "$RUN/guest.log"
