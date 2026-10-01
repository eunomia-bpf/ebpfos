#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=$(realpath "${1:?kernel bzImage}")
run=$(realpath -m "${2:?raw result directory}")
mode=${3:-linux}
case "$mode" in linux|component) ;; *) exit 2 ;; esac
mkdir -p "$run/rootfs/dev" "$run/rootfs/proc"
gcc -O2 -Wall -Wextra -Werror -pthread -static \
  -o "$run/rootfs/eventfd-oracle" \
  "$root/experiments/w-blocking/eventfd-oracle.c" \
  > "$run/build.log" 2>&1
gcc -O2 -static -o "$run/rootfs/exit" \
  "$root/experiments/e1-carrier/exit.c" >> "$run/build.log" 2>&1
cp /bin/busybox "$run/rootfs/busybox"
cat > "$run/rootfs/init" <<EOF
#!/busybox sh
/busybox mount -t proc proc /proc
/busybox mount -t devtmpfs devtmpfs /dev
echo W_EVENTFD_GUEST_BEGIN
/busybox uname -a
/eventfd-oracle $mode
echo W_EVENTFD_ORACLE_RC \$?
echo W_EVENTFD_GUEST_END
/exit
EOF
chmod +x "$run/rootfs/init"
mknod "$run/rootfs/dev/console" c 5 1
(cd "$run/rootfs" && find . -print | cpio -o -H newc \
  2> "$run/cpio.log" | gzip -1 > "$run/initramfs.cpio.gz")
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 \
  -m 2048 -device isa-debug-exit,iobase=0xf4,iosize=0x04 \
  -kernel "$image" -initrd "$run/initramfs.cpio.gz" \
  -append 'console=ttyS0 init=/init panic=-1' \
  -nographic -no-reboot > "$run/guest.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$run/qemu-exit-code.txt"
test "$rc" -eq 1
grep -q "^W_EVENTFD_$(printf '%s' "$mode" | tr '[:lower:]' '[:upper:]')_PASS" "$run/guest.log"
grep -q '^W_EVENTFD_ORACLE_RC 0' "$run/guest.log"
