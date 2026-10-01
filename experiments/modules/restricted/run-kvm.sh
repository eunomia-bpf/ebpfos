#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
BUILD=${M3_BUILD:-"$ROOT/.build/m3-nullblk-x86_64"}
RUN=${M3_RUN:-"$ROOT/results/m3-restricted-live-$(date -u +%Y%m%dT%H%M%SZ)"}
mkdir -p "$RUN"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
test -r /dev/kvm
clang --target=bpf -O2 -g0 -c \
    "$ROOT/experiments/modules/restricted/fault.bpf.c" \
    -o "$RUN/fault.bpf.o"
python3 "$ROOT/tools/componentizer/context/build_block_completion.py" \
    "$ROOT/experiments/modules/restricted/nullblk.json" \
    --out "$RUN/provider" > "$RUN/provider-build.log"
if [ "${M3_REUSE_KERNEL:-0}" != 1 ]; then
    make -C "$ROOT/kernel" O="$BUILD" LLVM=1 -j6 bzImage \
        > "$RUN/image-build.log" 2>&1
fi
python3 "$ROOT/tools/componentizer/context/build_route.py" \
    "$ROOT/experiments/modules/restricted/nullblk.json" \
    --build "$BUILD" --out "$RUN/route" > "$RUN/route-build.log"
if ! cmp -s "$RUN/route/restricted-block-route-generated.h" \
    "$ROOT/kernel/kernel/ebpfos/restricted-block-route-generated.h"; then
    test "${M3_REUSE_KERNEL:-0}" != 1
    cp "$RUN/route/restricted-block-route-generated.h" \
        "$ROOT/kernel/kernel/ebpfos/restricted-block-route-generated.h"
    make -C "$ROOT/kernel" O="$BUILD" LLVM=1 -j6 bzImage \
        > "$RUN/image-refresh.log" 2>&1
fi
STATUS_OFFSET=$(awk -F '\t' '{print $4}' "$RUN/route/route.tsv")
if [ "${M3_REUSE_KERNEL:-0}" != 1 ]; then
    EBPFOS_RESTRICTED_ROUTE_CONFIG="$RUN/route/route.tsv" \
        make -C "$ROOT/kernel" O="$BUILD" LLVM=1 -j4 \
        KCFLAGS="-fpass-plugin=$RUN/route/route-pass.so" \
        fs/configfs/configfs.ko drivers/block/null_blk/null_blk.ko \
        > "$RUN/module-build.log" 2>&1
fi
cc -O2 -static "$ROOT/experiments/e1-carrier/exit.c" -o "$RUN/exit"
cc -O2 -static -Wall -Wextra -Wno-unused-parameter -D__EXPORTED_HEADERS__ \
    -I"$ROOT/kernel/include/uapi" \
    -I"$BUILD/tools/bpf/resolve_btfids/libbpf/include" \
    "$ROOT/experiments/modules/restricted/oracle.c" \
    "$ROOT/kernel/tools/bpf/bpftool/libbpf/libbpf.a" -lelf -lz -lzstd \
    -o "$RUN/oracle"
for MODE in 1 2; do
    GUEST="$RUN/mode-$MODE"
    mkdir -p "$GUEST/rootfs/bin" "$GUEST/rootfs/dev" \
        "$GUEST/rootfs/proc" "$GUEST/rootfs/sys"
    cp /usr/bin/busybox "$GUEST/rootfs/bin/busybox"
    ln -s busybox "$GUEST/rootfs/bin/sh"
    cp "$RUN/oracle" "$GUEST/rootfs/bin/oracle"
    cp "$RUN/exit" "$GUEST/rootfs/exit"
    cp "$RUN/provider/restricted.bpf.o" "$GUEST/rootfs/"
    cp "$RUN/fault.bpf.o" "$GUEST/rootfs/"
    cp "$BUILD/fs/configfs/configfs.ko" "$GUEST/rootfs/"
    cp "$BUILD/drivers/block/null_blk/null_blk.ko" "$GUEST/rootfs/"
    cat > "$GUEST/rootfs/init" <<INIT
#!/bin/sh
export PATH=/bin
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t devtmpfs devtmpfs /dev
busybox insmod /configfs.ko
busybox insmod /null_blk.ko nr_devices=1 irqmode=$MODE memory_backed=0 no_sched=1 shared_tags=0 poll_queues=0 completion_nsec=100000
/bin/oracle $MODE $STATUS_OFFSET
status=\$?
printf 'M3_RESTRICTED_ORACLE_RC=%s\\n' "\$status"
busybox sleep 1
/exit "\$status"
INIT
    chmod +x "$GUEST/rootfs/init"
    mknod "$GUEST/rootfs/dev/console" c 5 1
    (cd "$GUEST/rootfs" && find . -print | cpio -o -H newc \
        2> "$GUEST/cpio.log" | gzip -1 > "$GUEST/initramfs.cpio.gz")
    set +e
    timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host \
        -smp 4 -m 2048 -device isa-debug-exit,iobase=0xf4,iosize=0x04 \
        -kernel "$BUILD/arch/x86/boot/bzImage" \
        -initrd "$GUEST/initramfs.cpio.gz" \
        -append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot \
        > "$GUEST/guest.log" 2>&1
    result=$?
    set -e
    printf 'mode=%s qemu_rc=%s raw=%s\n' "$MODE" "$result" "$GUEST/guest.log"
    test "$result" -eq 1
    grep -q "M3_RESTRICTED_PASS mode=$MODE" "$GUEST/guest.log"
    grep -q '^M3_RESTRICTED_ORACLE_RC=0' "$GUEST/guest.log"
done
