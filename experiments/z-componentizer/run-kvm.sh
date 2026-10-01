#!/bin/sh
# SPDX-License-Identifier: GPL-2.0
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
RUN=${Z_RUN:-"$ROOT/results/z-kvm-$(date -u +%Y%m%dT%H%M%SZ)"}
OBJECT=${Z_OBJECT:?set Z_OBJECT to the component object to test}
IMAGE=${Z_IMAGE:-"$ROOT/.build/e1-upstream/build/arch/x86/boot/bzImage"}
mkdir -p "$RUN/rootfs/bin" "$RUN/rootfs/proc" "$RUN/rootfs/sys" "$RUN/rootfs/dev"
RUN=$(CDPATH='' cd -- "$RUN" && pwd)
cp "$OBJECT" "$RUN/rootfs/component.o"
gcc -O2 -Wall -I "$ROOT/kernel/tools/lib" -o "$RUN/rootfs/z-load" \
  "$ROOT/experiments/z-componentizer/load.c" -l:libbpf.so.1 -lelf -lz
gcc -O2 -static -o "$RUN/rootfs/z-exit" "$ROOT/experiments/e1-carrier/exit.c"
cp /usr/bin/busybox "$RUN/rootfs/bin/busybox"
ln -s busybox "$RUN/rootfs/bin/sh"
if [ "${Z_RUN_TEST:-0}" = 1 ]; then touch "$RUN/rootfs/run-test"; fi
ldd "$RUN/rootfs/z-load" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
  mkdir -p "$RUN/rootfs$(dirname "$lib")"
  cp -L "$lib" "$RUN/rootfs$lib"
done
cat > "$RUN/rootfs/init" <<'INIT'
#!/bin/sh
export PATH=/bin:/usr/bin
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
printf 'Z_GUEST_BEGIN\n'
/bin/busybox uname -a
if [ -f /run-test ]; then /z-load /component.o --run; else /z-load /component.o; fi
printf 'Z_LOAD_RC %s\n' "$?"
printf 'Z_GUEST_END\n'
/bin/busybox sleep 1
/z-exit
INIT
chmod +x "$RUN/rootfs/init"
mknod "$RUN/rootfs/dev/console" c 5 1
mknod "$RUN/rootfs/dev/null" c 1 3
(cd "$RUN/rootfs" && find . -print | cpio -o -H newc 2> "$RUN/cpio.log" | gzip -1 > "$RUN/initramfs.cpio.gz")
set +e
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2048 \
  -device isa-debug-exit,iobase=0xf4,iosize=0x04 -kernel "$IMAGE" \
  -initrd "$RUN/initramfs.cpio.gz" -append 'console=ttyS0 init=/init panic=-1' \
  -nographic -no-reboot > "$RUN/guest.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$RUN/qemu-exit-code.txt"
printf 'Z_RUN=%s QEMU_RC=%s\n' "$RUN" "$rc"
test "$rc" -eq 1
grep -q '^Z_GUEST_END' "$RUN/guest.log"
