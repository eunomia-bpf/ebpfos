#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
BUILD=${M3_BUILD:-"$ROOT/.build/m3-nullblk-x86_64"}
RUN=${M3_RUN:-"$ROOT/results/m3-restricted-bw-live-$(date -u +%Y%m%dT%H%M%SZ)"}
mkdir -p "$RUN/rootfs/bin" "$RUN/rootfs/dev" "$RUN/rootfs/proc" "$RUN/rootfs/sys"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
test -r /dev/kvm
python3 "$ROOT/tools/componentizer/context/build_queue_timer.py" \
    "$ROOT/experiments/modules/restricted/nullblk-bandwidth.json" \
    --out "$RUN/bandwidth" > "$RUN/bandwidth-build.log"
python3 "$ROOT/tools/componentizer/context/build_block_completion.py" \
    "$ROOT/experiments/modules/restricted/nullblk.json" \
    --out "$RUN/completion" > "$RUN/completion-build.log"
make -C "$ROOT/kernel" O="$BUILD" LLVM=1 -j6 bzImage \
    > "$RUN/image-build.log" 2>&1
python3 "$ROOT/tools/componentizer/context/build_route.py" \
    "$ROOT/experiments/modules/restricted/nullblk.json" \
    --build "$BUILD" --out "$RUN/route" > "$RUN/route-build.log"
python3 "$ROOT/tools/componentizer/context/build_queue_timer_route.py" \
    "$ROOT/experiments/modules/restricted/nullblk-bandwidth.json" \
    --build "$BUILD" --provider "$RUN/bandwidth" --out "$RUN/route" \
    > "$RUN/queue-route-build.log"
cmp "$RUN/route/restricted-block-route-generated.h" \
    "$ROOT/kernel/kernel/ebpfos/restricted-block-route-generated.h"
# Kbuild does not track pass configuration as a source dependency.
python3 -c 'from pathlib import Path; import sys; Path(sys.argv[1]).unlink(missing_ok=True)' \
    "$BUILD/drivers/block/null_blk/main.o"
EBPFOS_RESTRICTED_ROUTE_CONFIG="$RUN/route/route.tsv" \
EBPFOS_RESTRICTED_QUEUE_TIMER_CONFIG="$RUN/route/queue-timer-route.tsv" \
    make -C "$ROOT/kernel" O="$BUILD" LLVM=1 -j4 \
    KCFLAGS="-fpass-plugin=$RUN/route/route-pass.so" \
    fs/configfs/configfs.ko drivers/block/null_blk/null_blk.ko \
    > "$RUN/module-build.log" 2>&1
clang --target=bpf -O2 -g0 -c \
    "$ROOT/experiments/modules/restricted/fault.bpf.c" \
    -o "$RUN/fault.bpf.o"
cc -O2 -static -Wall -Wextra -D__EXPORTED_HEADERS__ \
    -I"$ROOT/kernel/include/uapi" \
    -I"$BUILD/tools/bpf/resolve_btfids/libbpf/include" \
    "$ROOT/experiments/modules/restricted/bandwidth-oracle.c" \
    "$ROOT/kernel/tools/bpf/bpftool/libbpf/libbpf.a" -lelf -lz -lzstd \
    -o "$RUN/oracle"
cc -O2 -static "$ROOT/experiments/e1-carrier/exit.c" -o "$RUN/exit"
cp /usr/bin/busybox "$RUN/rootfs/bin/busybox"
cp "$RUN/oracle" "$RUN/rootfs/bin/oracle"
cp "$RUN/exit" "$RUN/rootfs/exit"
cp "$RUN/bandwidth/restricted.bpf.o" "$RUN/rootfs/bandwidth.bpf.o"
cp "$RUN/completion/restricted.bpf.o" "$RUN/rootfs/completion.bpf.o"
cp "$RUN/fault.bpf.o" "$RUN/rootfs/"
cp "$BUILD/fs/configfs/configfs.ko" "$RUN/rootfs/"
cp "$BUILD/drivers/block/null_blk/null_blk.ko" "$RUN/rootfs/"
ln -s busybox "$RUN/rootfs/bin/sh"
cat > "$RUN/rootfs/init" <<'INIT'
#!/bin/sh
export PATH=/bin
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t devtmpfs devtmpfs /dev
busybox insmod /configfs.ko
busybox insmod /null_blk.ko nr_devices=1 mbps=1 irqmode=1 memory_backed=0 no_sched=1 shared_tags=0 poll_queues=0
/bin/oracle
status=$?
printf 'M3_BW_GUEST_RC=%s\n' "$status"
/exit "$status"
INIT
chmod +x "$RUN/rootfs/init"
mknod "$RUN/rootfs/dev/console" c 5 1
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
grep -q '^M3_BW_PASS' "$RUN/guest.log"
grep -q '^M3_BW_GUEST_RC=0' "$RUN/guest.log"
