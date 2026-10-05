#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Exercise enable-before-publication, lazy root resolution and direct drain
# using the existing function-route regression, without changing its oracle.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=$(realpath "${1:?kernel image required}")
provider=$(realpath "${2:?matching scalar provider required}")
result=$(realpath -m "${3:?raw result directory required}")
work=$root/.build/tools/s-root-locator
fs=$work/root
mkdir -p "$fs/bin" "$fs/dev" "$fs/proc" "$fs/sys" "$fs/opt" "$result"
libbpf=${COMPOSED_LIBBPF_STATIC:-"$root/.build/libbpf-syscall-probe/build/libbpf.a"}
gcc -O2 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
    -I "$root/kernel/tools/lib" -I "$root/kernel/include/uapi" \
    "$root/tests/component-function-route/runner.c" "$libbpf" \
    -lelf -lz -lzstd -o "$fs/runner" > "$result/build.log" 2>&1
cp /usr/bin/busybox "$fs/bin/busybox"
ln -sf busybox "$fs/bin/sh"
cp "$provider" "$fs/opt/function.o"
printf '%s\n' 'hello from the initramfs' > "$fs/hello"
ldd "$fs/runner" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\// && $1 !~ /:$/) print $1}' | sort -u |
while read -r lib; do
    mkdir -p "$fs$(dirname "$lib")"
    cp -L "$lib" "$fs$lib"
done
cat > "$fs/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/runner
status=$?
echo "S_ROOT_LOCATOR_GUEST_EXIT=$status"
/bin/busybox reboot -f
INIT
chmod +x "$fs/init"
(cd "$fs" && find . -print0 | cpio --null -o --format=newc) \
    | gzip -1 > "$work/initramfs.gz" 2> "$result/cpio.log"
sha256sum "$image" "$provider" "$libbpf" > "$result/inputs.sha256"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 3072M \
    -kernel "$image" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 function_route.own_entry=1' \
    -nographic -no-reboot > "$result/console.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" > "$result/qemu-exit.txt"
test "$status" -eq 0
grep -q '^FUNCTION_ROUTE_PASS ' "$result/console.log"
grep -q '^S_ROOT_LOCATOR_GUEST_EXIT=0' "$result/console.log"
printf 'S_ROOT_LOCATOR_KVM_PASS console=%s\n' "$result/console.log"
