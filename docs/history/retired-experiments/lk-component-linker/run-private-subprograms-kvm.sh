#!/bin/sh
set -eu
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
image=$(realpath "${1:?existing kernel image required}")
object=$(realpath "${2:?compiled division fixture required}")
result=$(realpath -m "${3:?raw result directory required}")
work=$root/.build/lk-component-linker/private-execution
fs=$work/rootfs
mkdir -p "$fs/bin" "$fs/dev" "$fs/proc" "$fs/sys" "$result"
gcc -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
    "$root/experiments/lk-component-linker/private-subprogram-run.c" \
    /workspaces/canonical/20261005-4a73cdb32/libbpf-current-cc0b.a \
    -lelf -lz -lzstd -o "$fs/private-run" > "$result/build.log" 2>&1
cp "$object" "$fs/provider.o"
cp /bin/busybox "$fs/bin/busybox"
ldd "$fs/private-run" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
    mkdir -p "$fs$(dirname "$lib")"
    cp -L "$lib" "$fs$lib"
done
cat > "$fs/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
/private-run /provider.o
status=$?
echo "LK_PRIVATE_GUEST_EXIT=$status"
/bin/busybox sleep 1
/bin/busybox reboot -f
INIT
chmod +x "$fs/init"
(cd "$fs" && find . -print0 | cpio --null -o --format=newc 2> "$result/cpio.log") |
    gzip -1 > "$work/initramfs.gz"
sha256sum "$image" "$object" > "$result/inputs.sha256"
timeout 90 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G \
    -kernel "$image" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
    > "$result/console.log" 2>&1
rg -q '^LK_PRIVATE_RUN_PASS' "$result/console.log"
rg -q '^LK_PRIVATE_GUEST_EXIT=0' "$result/console.log"
rm -rf "$fs"
rm -f "$work/initramfs.gz"
echo "LK_PRIVATE_EXECUTION_DONE $result"
