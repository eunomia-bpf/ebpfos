#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
BUILD=${M3_BUILD:-"$ROOT/.build/m3-nullblk-x86_64"}
RUN=${M3_RUN:-"$ROOT/results/m3-nullblk-native-$(date -u +%Y%m%dT%H%M%SZ)"}
mkdir -p "$RUN/rootfs/bin" "$RUN/rootfs/dev" "$RUN/rootfs/proc" \
    "$RUN/rootfs/sys" "$RUN/rootfs/opt/m3"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
test -r /dev/kvm
cp /usr/bin/busybox "$RUN/rootfs/bin/busybox"
ln -s busybox "$RUN/rootfs/bin/sh"
cp "$BUILD/fs/configfs/configfs.ko" "$RUN/rootfs/configfs.ko"
cp "$BUILD/drivers/block/null_blk/null_blk.ko" "$RUN/rootfs/null_blk.ko"
cc -O2 -static "$ROOT/experiments/e1-carrier/exit.c" -o "$RUN/rootfs/exit"
if [ "${M3_FAULT_PROVIDER:-0}" = 1 ] && [ -z "${M3_GENERATED_PACKAGE_DIR:-}" ]; then
    M3_GENERATED_PACKAGE_DIR="$RUN/fault-package"
    mkdir -p "$M3_GENERATED_PACKAGE_DIR"
    clang --target=bpf -mcpu=v3 -O2 -g -c \
        "$ROOT/experiments/modules/null_blk/postentry-fault.bpf.c" \
        -o "$M3_GENERATED_PACKAGE_DIR/provider.bpf.o"
    python3 "$ROOT/experiments/modules/null_blk/package.py" \
        --object "$M3_GENERATED_PACKAGE_DIR/provider.bpf.o" \
        --output "$M3_GENERATED_PACKAGE_DIR" > "$RUN/package.log"
fi
SOURCE_FLAGS=
SOURCE_LINK=
if [ "${M3_SOURCE_PROVIDER:-0}" = 1 ] || [ -n "${M3_GENERATED_PACKAGE_DIR:-}" ]; then
    if [ -n "${M3_GENERATED_PACKAGE_DIR:-}" ]; then
        cp "$M3_GENERATED_PACKAGE_DIR/provider.bpf.o" \
            "$RUN/rootfs/opt/m3/null-provider.bpf.o"
        cp "$M3_GENERATED_PACKAGE_DIR/provider.descriptor.bin" \
            "$RUN/rootfs/opt/m3/"
    else
        sh "$ROOT/experiments/modules/null_blk/build-source-provider.sh" \
            "$RUN/source-provider" > "$RUN/source-provider.log"
        python3 "$ROOT/experiments/modules/null_blk/package.py" \
            --object "$RUN/source-provider/null-provider.bpf.o" \
            --output "$RUN/records" > "$RUN/package.log"
        cp "$RUN/source-provider/null-provider.bpf.o" "$RUN/records/"* \
            "$RUN/rootfs/opt/m3/"
    fi
    SOURCE_FLAGS="-DM3_SOURCE_PROVIDER -I$ROOT/cmd -I$ROOT/kernel/tools/lib -I$BUILD/tools/bpf/resolve_btfids/libbpf/include"
    if [ "${M3_FAULT_PROVIDER:-0}" = 1 ]; then
        SOURCE_FLAGS="$SOURCE_FLAGS -DM3_FAULT_PROVIDER"
    fi
    SOURCE_LINK="$ROOT/cmd/ebpfos-elf.c $ROOT/kernel/tools/bpf/bpftool/libbpf/libbpf.a -lelf -lz -lzstd"
    if [ -f "$ROOT/cmd/ebpfos-sha256.c" ]; then
        SOURCE_LINK="$SOURCE_LINK $ROOT/cmd/ebpfos-sha256.c"
    fi
fi
if [ "${M3_ROUTE:-0}" = 1 ] || [ "${M3_SOURCE_PROVIDER:-0}" = 1 ] || [ -n "${M3_GENERATED_PACKAGE_DIR:-}" ]; then
    cc -O2 -static -pthread -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
        $SOURCE_FLAGS -I"$ROOT/kernel/include/uapi" \
        "$ROOT/experiments/modules/null_blk/oracle.c" $SOURCE_LINK \
        -o "$RUN/rootfs/bin/m3-null-oracle"
fi
cat > "$RUN/rootfs/init" <<'INIT'
#!/bin/sh
export PATH=/bin:/sbin:/usr/bin:/usr/sbin
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t devtmpfs devtmpfs /dev
printf 'M3_NULL_NATIVE_BEGIN\n'
uname -a
busybox insmod /configfs.ko
busybox insmod /null_blk.ko nr_devices=1 irqmode=0 memory_backed=0 no_sched=1 shared_tags=0 poll_queues=0
status=$?
if [ "$status" -eq 0 ]; then
    busybox ls -l /dev/nullb0
    if [ -x /bin/m3-null-oracle ]; then
        /bin/m3-null-oracle
        status=$?
    else
        busybox dd if=/dev/zero of=/dev/nullb0 bs=4096 count=256 conv=fsync
        status=$?
        if [ "$status" -eq 0 ]; then
            busybox dd if=/dev/nullb0 of=/dev/null bs=4096 count=256
            status=$?
        fi
    fi
fi
if [ "$status" -eq 0 ]; then
    printf 'M3_NULL_NATIVE_PASS\n'
fi
printf 'M3_NULL_ORACLE_RC=%s\n' "$status"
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
grep -q '^M3_NULL_NATIVE_PASS' "$RUN/guest.log"
grep -q '^M3_NULL_ORACLE_RC=0' "$RUN/guest.log"
for phase in native fault_fallback return_native detached; do
    grep -q "^M3_NULL_CONCURRENT phase=$phase threads=2 operations=64 pass=1" "$RUN/guest.log"
done
if [ "${M3_ROUTE:-0}" = 1 ] || [ "${M3_SOURCE_PROVIDER:-0}" = 1 ] || [ -n "${M3_GENERATED_PACKAGE_DIR:-}" ]; then
    grep -q '^M3_MQ_FAULT_FALLBACK_PASS' "$RUN/guest.log"
fi
if [ "${M3_SOURCE_PROVIDER:-0}" = 1 ] || [ -n "${M3_GENERATED_PACKAGE_DIR:-}" ]; then
    grep -q '^M3_NULL_STOCK_VERIFIER_PASS' "$RUN/guest.log"
    if [ "${M3_FAULT_PROVIDER:-0}" = 1 ]; then
        grep -q '^M3_MQ_POSTENTRY_FAULT result=-1 errno=5 faults_added=1 native_added=0 component_entries=0' "$RUN/guest.log"
    else
    grep -q '^M3_NULL_SOURCE_TAKEOVER_PASS' "$RUN/guest.log"
    grep -q '^M3_NULL_CONCURRENT phase=source_component threads=2 operations=64 pass=1' "$RUN/guest.log"
    grep -q '^M3_NULL_LIVE_SWITCH pairs=.* component_added=.* native_added=.* pass=1' "$RUN/guest.log"
    fi
fi
