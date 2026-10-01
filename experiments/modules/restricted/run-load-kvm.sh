#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
BUILD=${M3_BUILD:-"$ROOT/.build/m3-nullblk-x86_64"}
LOADER=${M3_LOADER_SOURCE:-"$ROOT/experiments/modules/restricted/load.c"}
CONTRACT=${M3_CONTRACT:-"$ROOT/experiments/modules/restricted/nbd.json"}
RUN=${M3_RUN:-"$ROOT/results/m3-restricted-load-$(date -u +%Y%m%dT%H%M%SZ)"}
mkdir -p "$RUN/rootfs/bin" "$RUN/rootfs/dev"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
test -r /dev/kvm
test -r "$BUILD/arch/x86/boot/bzImage"
if [ -n "${M3_OBJECT:-}" ]; then
    OBJECT=$M3_OBJECT
    EXPECTED=${M3_EXPECTED:-1}
else
    EXPECTED=$(python3 -c 'import json,sys; print(1 + ("timer_callback" in json.load(open(sys.argv[1]))))' "$CONTRACT")
    python3 "$ROOT/tools/componentizer/context/build_block_completion.py" \
        "$CONTRACT" --out "$RUN/provider" > "$RUN/provider-build.log"
    OBJECT="$RUN/provider/restricted.bpf.o"
fi
cc -O2 -static -Wall -Wextra -D__EXPORTED_HEADERS__ \
    -I"$ROOT/kernel/include/uapi" \
    -I"$BUILD/tools/bpf/resolve_btfids/libbpf/include" \
    "$LOADER" \
    "$ROOT/kernel/tools/bpf/bpftool/libbpf/libbpf.a" -lelf -lz -lzstd \
    -o "$RUN/load"
cc -O2 -static "$ROOT/experiments/e1-carrier/exit.c" -o "$RUN/exit"
cp /usr/bin/busybox "$RUN/rootfs/bin/busybox"
cp "$RUN/load" "$RUN/rootfs/bin/load"
cp "$RUN/exit" "$RUN/rootfs/exit"
cp "$OBJECT" "$RUN/rootfs/restricted.bpf.o"
ln -s busybox "$RUN/rootfs/bin/sh"
cat > "$RUN/rootfs/init" <<'INIT'
#!/bin/sh
/bin/load
status=$?
printf 'M3_RESTRICTED_GUEST_RC=%s\n' "$status"
/exit "$status"
INIT
chmod +x "$RUN/rootfs/init"
mknod "$RUN/rootfs/dev/console" c 5 1
(cd "$RUN/rootfs" && find . -print | cpio -o -H newc \
    2> "$RUN/cpio.log" | gzip -1 > "$RUN/initramfs.cpio.gz")
set +e
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host \
    -smp 2 -m 1024 -device isa-debug-exit,iobase=0xf4,iosize=0x04 \
    -kernel "$BUILD/arch/x86/boot/bzImage" \
    -initrd "$RUN/initramfs.cpio.gz" \
    -append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot \
    > "$RUN/guest.log" 2>&1
result=$?
set -e
printf 'qemu_rc=%s raw=%s\n' "$result" "$RUN/guest.log"
test "$result" -eq 1
grep -q "^${M3_EXPECT_MARKER:-M3_RESTRICTED_LOAD_PASS programs=$EXPECTED}" "$RUN/guest.log"
grep -q '^M3_RESTRICTED_GUEST_RC=0' "$RUN/guest.log"
