#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
out=$(realpath -m "${1:?result directory required}")
image=${2:?kernel image required}
archive=${3:-$root/.build/u-field-libbpf/libbpf.a}
mkdir -p "$out/rootfs/bin" "$out/rootfs/dev" "$out/rootfs/proc" "$out/rootfs/sys"
clang-18 -target bpf -O2 -g -c \
  "$root/experiments/u-imports/generated_kfunc_probe.bpf.c" \
  -o "$out/rootfs/probe.bpf.o"
gcc -O2 -Wall -Wextra -Werror \
  -I "$root/kernel/tools/include/uapi" -I "$root/kernel/tools/include" \
  -I "$root/kernel/tools/lib" \
  "$root/experiments/u-imports/generated_kfunc_load.c" "$archive" \
  -lelf -lz -lzstd -o "$out/rootfs/generated-kfunc-load"
cp /usr/bin/busybox "$out/rootfs/bin/busybox"
ln -sf busybox "$out/rootfs/bin/sh"
for program in "$out/rootfs/generated-kfunc-load" "$out/rootfs/bin/busybox"; do
  ldd "$program" 2>/dev/null | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
  while read -r library; do
    mkdir -p "$out/rootfs$(dirname "$library")"
    cp -L "$library" "$out/rootfs$library"
  done
done
cat > "$out/rootfs/init" <<'INIT'
#!/bin/sh
export PATH=/bin:/usr/bin
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev 2>/dev/null || true
echo U_KFUNC_BEGIN
/generated-kfunc-load /probe.bpf.o
echo U_KFUNC_RC "$?"
echo U_KFUNC_END
/bin/busybox reboot -f
INIT
chmod +x "$out/rootfs/init"
test -e "$out/rootfs/dev/console" || mknod "$out/rootfs/dev/console" c 5 1
test -e "$out/rootfs/dev/null" || mknod "$out/rootfs/dev/null" c 1 3
(cd "$out/rootfs" && find . -print | cpio -o -H newc 2> "$out/cpio.log" |
 gzip -1 > "$out/initramfs.cpio.gz")
sha256sum "$image" > "$out/kernel-image.sha256"
git -C "$root/kernel" rev-parse HEAD > "$out/kernel-head.txt"
set +e
timeout 300 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3072 \
  -device isa-debug-exit,iobase=0xf4,iosize=0x04 -kernel "$image" \
  -initrd "$out/initramfs.cpio.gz" -append 'console=ttyS0 init=/init panic=-1' \
  -nographic -no-reboot > "$out/guest.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$out/qemu-exit-code.txt"
test "$rc" -eq 0
grep -q '^U_KFUNC_RC 0' "$out/guest.log"
grep -q '^KFUNC_LOAD flags=16 result=-' "$out/guest.log"
grep -q 'calling kernel function get_random_u64 is not allowed' "$out/guest.log"
grep -q '^KFUNC_LOAD flags=1040 result=0' "$out/guest.log"
! grep -q 'Kernel panic' "$out/guest.log"
