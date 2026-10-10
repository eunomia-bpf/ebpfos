#!/bin/sh
# Stock execution of compiler-produced callback fixtures, not native publication.
set -eu
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
image=$(realpath "${1:?retained kernel image}")
result=$(realpath "${2:?fixture results directory}")
work=$root/.build/lk-component-linker/indirect-member-guest
mkdir -p "$work" "$result"
gcc -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
    "$root/experiments/lk-component-linker/indirect-member-run.c" \
    /workspaces/canonical/20261004-f696333e3/libbpf-current-cc0b.a \
    -lelf -lz -lzstd -o "$work/runner" > "$result/guest-build.log" 2>&1
fs=$work/rootfs
mkdir -p "$fs/bin" "$fs/dev" "$fs/proc" "$fs/sys"
cp "$work/runner" "$fs/runner"
cp /bin/busybox "$fs/bin/busybox"
ldd "$work/runner" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
    mkdir -p "$fs$(dirname "$lib")"
    cp -L "$lib" "$fs$lib"
done
for mode in global static explicit-static; do
    cp "$result/$mode.o" "$fs/$mode.o"
    sha256sum "$result/$mode.o" >> "$result/guest-inputs.sha256"
done
cat > "$fs/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
/runner /global.o /static.o /explicit-static.o
status=$?
echo "LK_INDIRECT_GUEST_EXIT=$status"
/bin/busybox sleep 1
/bin/busybox reboot -f
INIT
chmod +x "$fs/init"
(cd "$fs" && find . -print0 | cpio --null -o --format=newc 2> "$result/cpio.log") |
    gzip -1 > "$work/initramfs.gz"
sha256sum "$image" > "$result/guest-image.sha256"
clang --version > "$result/compiler.txt"
printf '%s\n' "qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G -kernel $image -initrd $work/initramfs.gz -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot" > "$result/guest-command.txt"
timeout 90 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G \
    -kernel "$image" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
    > "$result/console.log" 2>&1
rg -q '^LK_INDIRECT_TOTAL programs_loaded=3 active=3 admitted_functions=3 comparisons=216 ' "$result/console.log"
rg -q '^LK_INDIRECT_DONE' "$result/console.log"
rg -q '^LK_INDIRECT_GUEST_EXIT=0' "$result/console.log"
rm -rf "$fs"
rm -f "$work/initramfs.gz"
echo "LK_INDIRECT_KVM_PASS $result"
