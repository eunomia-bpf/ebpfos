#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
RUN=${M3_RUN:-"$ROOT/results/m3-char-native-$(date -u +%Y%m%dT%H%M%SZ)"}
BUILD=${M3_BUILD:-"$ROOT/.build/kernel-x86_64"}
LARGE_ZERO_BYTES=${M3_LARGE_ZERO_BYTES:-16384}
mkdir -p "$RUN/rootfs/bin" "$RUN/rootfs/dev" "$RUN/rootfs/proc" \
    "$RUN/rootfs/sys" "$RUN/rootfs/opt/m3"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
test -r /dev/kvm
nice -n 10 make -C "$ROOT/kernel" O="$BUILD" headers_install \
    INSTALL_HDR_PATH="$RUN/headers" > "$RUN/headers.log" 2>&1
SOURCE_FLAGS=
SOURCE_LINK=
if [ "${M3_STRUCTOPS_BENCH:-0}" = 1 ]; then
    SOURCE_FLAGS="-DEBPFOS_STRUCTOPS_BENCH -I$ROOT/runtime/structops-eval"
fi
if [ "${M3_SOURCE_PROVIDER:-0}" = 1 ] || [ -n "${M3_GENERATED_PACKAGE_DIR:-}" ]; then
    mkdir -p "$RUN/objects" "$RUN/records"
    if [ -n "${M3_GENERATED_PACKAGE_DIR:-}" ]; then
        cp "$M3_GENERATED_PACKAGE_DIR/provider.bpf.o" \
            "$RUN/objects/char-provider.bpf.o"
        cp "$M3_GENERATED_PACKAGE_DIR/provider.descriptor.bin" "$RUN/records/"
        "$ROOT/kernel/tools/bpf/bpftool/bpftool" btf dump file "$BUILD/vmlinux" \
            format raw > "$RUN/btf.raw"
        python3 "$ROOT/tools/componentizer/package/rebind.py" \
            --object "$RUN/objects/char-provider.bpf.o" \
            --btf "$RUN/btf.raw" --out "$RUN/records" > "$RUN/rebind.log"
        SOURCE_FLAGS="$SOURCE_FLAGS -DM3_SOURCE_PROVIDER -DM3_GENERATED_PACKAGE -I$RUN/records -I$M3_GENERATED_PACKAGE_DIR"
    else
        sh "$ROOT/experiments/modules/char/build-source-provider.sh" \
            "$RUN/source-provider" > "$RUN/source-provider.log"
        cp "$RUN/source-provider/char-provider.bpf.o" "$RUN/objects/"
        "$ROOT/kernel/tools/bpf/bpftool/bpftool" btf dump file "$BUILD/vmlinux" \
            format raw > "$RUN/btf.raw"
        python3 "$ROOT/experiments/modules/char/package.py" \
            --objects "$RUN/objects" --output "$RUN/records" --btf "$RUN/btf.raw" \
            > "$RUN/package.log"
        SOURCE_FLAGS="$SOURCE_FLAGS -DM3_SOURCE_PROVIDER -DM3_PACKAGE_EFFECT_NAMES -I$RUN/records"
    fi
    cp "$RUN/objects/char-provider.bpf.o" "$RUN/records/"* \
        "$RUN/rootfs/opt/m3/"
    SOURCE_FLAGS="$SOURCE_FLAGS -I$ROOT/cmd -I$ROOT/kernel/tools/lib -I$BUILD/tools/bpf/resolve_btfids/libbpf/include"
    SOURCE_LINK="$ROOT/cmd/ebpfos-elf.c $ROOT/kernel/tools/bpf/bpftool/libbpf/libbpf.a -lelf -lz -lzstd"
    if [ -f "$ROOT/cmd/ebpfos-sha256.c" ]; then
        SOURCE_LINK="$SOURCE_LINK $ROOT/cmd/ebpfos-sha256.c"
    fi
fi
cc -O2 -static -pthread -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
    $SOURCE_FLAGS -DM3_LARGE_ZERO_BYTES="$LARGE_ZERO_BYTES" \
    -I"$RUN/headers/include" \
    "$ROOT/experiments/modules/char/oracle.c" $SOURCE_LINK \
    -o "$RUN/rootfs/bin/m3-char-oracle"
cc -O2 -static "$ROOT/experiments/e1-carrier/exit.c" -o "$RUN/rootfs/exit"
cp /usr/bin/busybox "$RUN/rootfs/bin/busybox"
ln -s busybox "$RUN/rootfs/bin/sh"
if [ -n "${M3_POST_BIN:-}" ]; then
    cp "$M3_POST_BIN" "$RUN/rootfs/bin/m3-post"
fi
cat > "$RUN/rootfs/init" <<'INIT'
#!/bin/sh
export PATH=/bin:/sbin:/usr/bin:/usr/sbin
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t devtmpfs devtmpfs /dev
busybox dmesg -n 1 2>/dev/null || true
printf 'M3_CHAR_NATIVE_BEGIN\n'
uname -a
/bin/m3-char-oracle
status=$?
printf 'M3_CHAR_ORACLE_RC=%s\n' "$status"
if [ "$status" -eq 0 ] && [ -x /bin/m3-post ]; then
    /bin/m3-post
    status=$?
    printf 'M3_POST_RC=%s\n' "$status"
fi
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
grep -q '^M3_CHAR_NATIVE_PASS' "$RUN/guest.log"
grep -q '^M3_CHAR_ORACLE_RC=0' "$RUN/guest.log"
grep -q "^M3_LARGE_ZERO_VECTOR phase=native count=$LARGE_ZERO_BYTES" "$RUN/guest.log"
grep -q "^M3_LARGE_NULL_WRITE phase=native count=$LARGE_ZERO_BYTES" "$RUN/guest.log"
for name in null zero; do
    grep -q "^M3_LARGE_DISCARD_VECTOR name=$name phase=native count=$LARGE_ZERO_BYTES" "$RUN/guest.log"
done
for kind in scalar vector; do
    for pages in 1 15; do
        grep -q "^M3_ZERO_USER_FAULT kind=$kind phase=native good_pages=$pages " "$RUN/guest.log"
    done
done
if [ "${M3_SOURCE_PROVIDER:-0}" = 1 ] || [ -n "${M3_GENERATED_PACKAGE_DIR:-}" ]; then
    grep -q '^M3_STOCK_VERIFIER_PASS' "$RUN/guest.log"
    grep -q '^M3_SOURCE_TAKEOVER_PASS name=null' "$RUN/guest.log"
    grep -q '^M3_SOURCE_TAKEOVER_PASS name=zero' "$RUN/guest.log"
    grep -q '^M3_SOURCE_TAKEOVER_PASS name=full' "$RUN/guest.log"
    grep -q '^M3_TWO_GATE_HANDOFF_PASS name=null' "$RUN/guest.log"
    grep -q '^M3_TWO_GATE_HANDOFF_PASS name=zero' "$RUN/guest.log"
    grep -q '^M3_TWO_GATE_HANDOFF_PASS name=full' "$RUN/guest.log"
    grep -q '^M3_FIRST_PUBLISH_ROLLBACK_PASS' "$RUN/guest.log"
    grep -q '^M3_FAULT_FALLBACK_PASS name=zero' "$RUN/guest.log"
    grep -q "^M3_LARGE_ZERO_READ phase=native count=$LARGE_ZERO_BYTES" "$RUN/guest.log"
    grep -q "^M3_LARGE_ZERO_READ phase=component count=$LARGE_ZERO_BYTES" "$RUN/guest.log"
    grep -q "^M3_LARGE_ZERO_VECTOR phase=component count=$LARGE_ZERO_BYTES" "$RUN/guest.log"
    grep -q "^M3_LARGE_NULL_WRITE phase=component count=$LARGE_ZERO_BYTES" "$RUN/guest.log"
    for name in null zero; do
        grep -q "^M3_LARGE_DISCARD_VECTOR name=$name phase=component count=$LARGE_ZERO_BYTES" "$RUN/guest.log"
    done
    if [ "$LARGE_ZERO_BYTES" -gt 65536 ]; then
        grep -q '^M3_LARGE_NATIVE_FALLBACK name=null entries=2' "$RUN/guest.log"
        grep -q '^M3_LARGE_NATIVE_FALLBACK name=zero entries=3' "$RUN/guest.log"
    fi
    for kind in scalar vector; do
        for pages in 1 15; do
            grep -q "^M3_ZERO_USER_FAULT kind=$kind phase=component good_pages=$pages " "$RUN/guest.log"
        done
    done
fi
