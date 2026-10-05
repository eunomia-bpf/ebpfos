#!/bin/sh
# Exercise a linked object with I/S's existing native pointer oracle.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=$(realpath "${1:?existing I/S pointer-oracle image required}")
object=$(realpath "${2:?linked pointer-context object required}")
runner=$(realpath "${3:?existing I pointer-run executable required}")
result=$(realpath -m "${4:?raw result directory required}")
work=$root/.build/lk-component-linker/pointer-execution
fs=$work/rootfs
mkdir -p "$fs/bin" "$fs/dev" "$fs/proc" "$fs/sys" "$result"
cp "$object" "$fs/provider.o"
cp "$runner" "$fs/pointer-run"
cp /bin/busybox "$fs/bin/busybox"
ldd "$runner" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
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
/pointer-run /provider.o
status=$?
echo "LK_POINTER_GUEST_EXIT=$status"
/bin/busybox sleep 2
/bin/busybox reboot -f
INIT
chmod +x "$fs/init"
(cd "$fs" && find . -print0 | cpio --null -o --format=newc 2> "$result/cpio.log") |
    gzip -1 > "$work/initramfs.gz"
sha256sum "$image" "$object" "$runner" > "$result/inputs.sha256"
timeout 90 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G \
    -kernel "$image" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0 nokaslr' -nographic -no-reboot \
    > "$result/console.log" 2>&1
rg -q '^I_POINTER_PASS .*compared=3000 .*pointer_identity=1 null_result=1 rebind=1' "$result/console.log"
rg -q '^LK_POINTER_GUEST_EXIT=0' "$result/console.log"
rm -rf "$fs"
rm -f "$work/initramfs.gz"
echo 'LK_POINTER_EXECUTION_DONE programs_loaded=2 unique_fixture_functions=1 per_call_cost=unmeasured busybox_composed=0'
