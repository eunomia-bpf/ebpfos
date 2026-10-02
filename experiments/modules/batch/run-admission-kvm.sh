#!/bin/sh
# SPDX-License-Identifier: MIT
# Load any generated package set on the stock verifier in one KVM guest.
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
BUILD=${M3_BUILD:-"$ROOT/.build/kernel-x86_64"}
RUN=${M3_RUN:-"$ROOT/results/m3-batch-admission-$(date -u +%Y%m%dT%H%M%SZ)"}
test "$#" -gt 0
test -r /dev/kvm
mkdir -p "$RUN/rootfs/bin" "$RUN/rootfs/dev"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
"$ROOT/kernel/tools/bpf/bpftool/bpftool" btf dump file "$BUILD/vmlinux" \
    format raw > "$RUN/btf.raw"
python3 "$ROOT/experiments/modules/batch/prepare-admission.py" \
    --out "$RUN" --btf "$RUN/btf.raw" "$@"
nice -n 10 make -C "$ROOT/kernel" O="$BUILD" headers_install \
    INSTALL_HDR_PATH="$RUN/headers" > "$RUN/headers.log" 2>&1
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
    -I"$RUN" -I"$RUN/headers/include" -I"$ROOT/cmd" \
    -I"$ROOT/kernel/tools/lib" \
    -I"$BUILD/tools/bpf/resolve_btfids/libbpf/include" \
    "$ROOT/experiments/modules/batch/load-admission.c" \
    "$ROOT/cmd/ebpfos-elf.c" \
    "$ROOT/kernel/tools/bpf/bpftool/libbpf/libbpf.a" -lelf -lz -lzstd \
    -o "$RUN/rootfs/bin/load-admission"
cc -O2 -static "$ROOT/experiments/e1-carrier/exit.c" -o "$RUN/rootfs/exit"
cp /usr/bin/busybox "$RUN/rootfs/bin/busybox"
ln -s busybox "$RUN/rootfs/bin/sh"
cat > "$RUN/rootfs/init" <<'INIT'
#!/bin/sh
/bin/busybox dmesg -n 1 2>/dev/null || true
/bin/load-admission
status=$?
printf 'M3_BATCH_GUEST_RC=%s\n' "$status"
/exit
INIT
chmod +x "$RUN/rootfs/init"
mknod "$RUN/rootfs/dev/console" c 5 1
(cd "$RUN/rootfs" && find . -print | cpio -o -H newc \
    2> "$RUN/cpio.log" | gzip -1 > "$RUN/initramfs.cpio.gz")
printf 'image=%s\n' "$BUILD/arch/x86/boot/bzImage" > "$RUN/command.txt"
set +e
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host \
    -smp 2 -m 1024 -device isa-debug-exit,iobase=0xf4,iosize=0x04 \
    -kernel "$BUILD/arch/x86/boot/bzImage" -initrd "$RUN/initramfs.cpio.gz" \
    -append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot \
    > "$RUN/guest.log" 2>&1
result=$?
set -e
printf 'qemu_rc=%s raw=%s\n' "$result" "$RUN/guest.log"
test "$result" -eq 1
grep -q '^M3_BATCH_GUEST_RC=0' "$RUN/guest.log"
