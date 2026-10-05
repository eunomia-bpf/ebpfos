#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=$(realpath "${1:?matching kernel image required}")
object=$(realpath "${2:?fixture BPF object required}")
out=$(realpath -m "${3:?raw output directory required}")
mkdir -p "$out"
work=$(mktemp -d /tmp/i-indirect-kvm.XXXXXX)
trap 'rm -rf "$work"' EXIT HUP INT TERM
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt" "$work/root/proc" "$work/root/sys"
set --
if [ "${I_STATIC_SELECTED_QUERY_RUN:-0}" = 1 ]; then
  set -- -DI_STATIC_KEY -DI_STATIC_QUERY_ONLY -DI_STATIC_SELECTED_QUERY
elif [ "${I_STATIC_KERNEL_TARGET_RUN:-0}" = 1 ]; then
  set -- -DI_STATIC_KEY -DI_STATIC_KERNEL_TARGET
elif [ "${I_STATIC_QUERY_ONLY_RUN:-0}" = 1 ]; then
  set -- -DI_STATIC_KEY -DI_STATIC_QUERY_ONLY
elif [ "${I_STATIC_KEY_RUN:-0}" = 1 ]; then
  set -- -DI_STATIC_KEY
fi
cc -O2 -Wall -Wextra -Werror -I"$root/kernel/tools/lib" \
  -I"$root/kernel/include/uapi" -D__EXPORTED_HEADERS__ \
  "$@" "$root/experiments/i-indirect/fixture-runner.c" \
  "$root/.build/libbpf-syscall-probe/build/libbpf.a" -lelf -lz \
  -o "$work/root/bin/runner"
cp /bin/busybox "$work/root/bin/busybox"
cp "$object" "$work/root/opt/fixture.o"
ldd "$work/root/bin/runner" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
  mkdir -p "$work/root$(dirname "$lib")"
  cp -L "$lib" "$work/root$lib"
done
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/runner
status=$?
echo "INDIRECT_GUEST_EXIT $status"
/bin/busybox poweroff -f
INIT
chmod +x "$work/root/init"
mknod "$work/root/dev/console" c 5 1
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc --quiet) | gzip -1 > "$work/initramfs.gz"
sha256sum "$image" > "$out/image.sha256"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
  -kernel "$image" -initrd "$work/initramfs.gz" \
  -append 'console=ttyS0 panic=-1 init=/init nokaslr' -nographic -no-reboot \
  > "$out/guest.log" 2>&1
status=$?
set -e
printf 'qemu_status=%s\n' "$status" > "$out/status.txt"
grep 'INDIRECT_' "$out/guest.log"
grep -q 'INDIRECT_FIXTURE_PASS' "$out/guest.log"
grep -q 'INDIRECT_GUEST_EXIT 0' "$out/guest.log"
