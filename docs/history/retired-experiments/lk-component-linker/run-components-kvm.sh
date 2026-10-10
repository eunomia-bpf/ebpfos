#!/bin/sh
set -eu
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
image=$(realpath "${1:?existing matching kernel image required}")
result=$(realpath -m "${2:?raw results directory required}")
shift 2
test "$#" -gt 0
work=$root/.build/lk-component-linker/component-admission
mkdir -p "$work" "$result"
gcc -O2 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ -I "$root/kernel/tools/lib" \
    -I "$root/kernel/include/uapi" \
    "$root/experiments/lk-component-linker/component-admit.c" \
    /workspaces/canonical/20261004-f696333e3/libbpf-current-cc0b.a \
    -lelf -lz -lzstd -o "$work/component-admit" > "$result/runner-build.log" 2>&1
fs=$work/rootfs
mkdir -p "$fs/bin" "$fs/dev" "$fs/proc" "$fs/sys"
cp "$work/component-admit" "$fs/"
cp /bin/busybox "$fs/bin/busybox"
ldd "$work/component-admit" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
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
INIT
if test "${LK_USE_L1:-0}" = 1; then
    printf 'export LK_USE_L1=1\n' >> "$fs/init"
fi
if test -n "${LK_TEST_RETURNS:-}"; then
    cp "$LK_TEST_RETURNS" "$fs/test-returns.tsv"
    cp "$LK_TEST_RETURNS" "$result/test-returns.tsv"
    printf 'export LK_TEST_RETURNS=/test-returns.tsv\n' >> "$fs/init"
fi
printf '/component-admit' >> "$fs/init"
index=0
while test "$#" -gt 0; do
    object=$(realpath "$1")
    inventory=$(realpath "${2:?member inventory required for each object}")
    shift 2
    cp "$object" "$fs/object-$index.o"
    cp "$inventory" "$fs/members-$index.tsv"
    sha256sum "$object" "$inventory" >> "$result/inputs.sha256"
    printf ' /object-%s.o /members-%s.tsv' "$index" "$index" >> "$fs/init"
    index=$((index + 1))
done
cat >> "$fs/init" <<'INIT'

status=$?
echo "LK_COMPONENT_GUEST_EXIT=$status"
/bin/busybox sleep 1
/bin/busybox reboot -f
INIT
chmod +x "$fs/init"
(cd "$fs" && find . -print0 | cpio --null -o --format=newc 2> "$result/cpio.log") |
    gzip -1 > "$work/initramfs.gz"
sha256sum "$image" > "$result/image.sha256"
clang --version > "$result/compiler.txt"
printf '%s\n' "qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G -kernel $image -initrd $work/initramfs.gz -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot" > "$result/guest-command.txt"
timeout 90 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G \
    -kernel "$image" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
    > "$result/console.log" 2>&1
rg -q '^LK_COMPONENT_CPUS 4' "$result/console.log"
rg -q '^LK_COMPONENT_DIAGNOSTIC_DONE' "$result/console.log"
rg -q '^LK_COMPONENT_GUEST_EXIT=0' "$result/console.log"
rm -rf "$fs"
rm -f "$work/initramfs.gz"
echo "LK_COMPONENT_ADMISSION_DIAGNOSTIC_DONE $result"
