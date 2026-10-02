#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
BUILD=${M3_BUILD:-"$ROOT/.build/kernel-x86_64"}
RUN=${M3_RUN:-"$ROOT/results/m3-bops-postentry-$(date -u +%Y%m%dT%H%M%SZ)"}
mkdir -p "$RUN/rootfs/bin" "$RUN/rootfs/dev" "$RUN/rootfs/proc" \
    "$RUN/rootfs/sys" "$RUN/rootfs/opt/m3"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
PACKAGE=${M3_FAULT_PACKAGE:-"$RUN/fault-package"}
if [ -z "${M3_FAULT_PACKAGE:-}" ]; then
    mkdir -p "$PACKAGE"
    clang --target=bpf -mcpu=v3 -O2 -g -c \
        "$ROOT/experiments/modules/null_blk/postentry-fault.bpf.c" \
        -o "$PACKAGE/provider.bpf.o"
    python3 "$ROOT/experiments/modules/null_blk/package.py" \
        --object "$PACKAGE/provider.bpf.o" --output "$PACKAGE" \
        > "$RUN/package.log"
fi
test -r /dev/kvm
cp /usr/bin/busybox "$RUN/rootfs/bin/busybox"
ln -s busybox "$RUN/rootfs/bin/sh"
cp "$BUILD/drivers/block/brd.ko" "$RUN/rootfs/brd.ko"
cp "$PACKAGE/provider.bpf.o" "$PACKAGE/provider.descriptor.bin" \
    "$RUN/rootfs/opt/m3/"
LINK="$ROOT/cmd/ebpfos-elf.c $ROOT/kernel/tools/bpf/bpftool/libbpf/libbpf.a -lelf -lz -lzstd"
if [ -f "$ROOT/cmd/ebpfos-sha256.c" ]; then
    LINK="$LINK $ROOT/cmd/ebpfos-sha256.c"
fi
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
    -I"$ROOT/cmd" -I"$ROOT/kernel/tools/lib" \
    -I"$BUILD/tools/bpf/resolve_btfids/libbpf/include" \
    -I"$ROOT/kernel/include/uapi" \
    "$ROOT/experiments/modules/null_blk/bops-postentry-oracle.c" $LINK \
    -o "$RUN/rootfs/bin/m3-bops-oracle"
cc -O2 -static "$ROOT/experiments/e1-carrier/exit.c" -o "$RUN/rootfs/exit"
cat > "$RUN/rootfs/init" <<'INIT'
#!/bin/sh
export PATH=/bin:/sbin:/usr/bin:/usr/sbin
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t devtmpfs devtmpfs /dev
uname -a
busybox insmod /brd.ko
status=$?
if [ "$status" -eq 0 ]; then
    /bin/m3-bops-oracle
    status=$?
fi
printf 'M3_BOPS_ORACLE_RC=%s\n' "$status"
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
grep -q '^M3_BOPS_VERIFIER_PASS' "$RUN/guest.log"
grep -q '^M3_BOPS_ABSENT_FALLBACK faults=1' "$RUN/guest.log"
grep -q '^M3_BOPS_POSTENTRY_FAULT result=-1 errno=5 faults_added=1 native_added=0 component_entries=0' "$RUN/guest.log"
grep -q '^M3_BOPS_POSTENTRY_PASS' "$RUN/guest.log"
grep -q '^M3_BOPS_ORACLE_RC=0' "$RUN/guest.log"
