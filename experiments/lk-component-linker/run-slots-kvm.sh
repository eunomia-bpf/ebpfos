#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=$(realpath "${1:?existing S direct-slot image required}")
result=$(realpath -m "${2:?raw results directory required}")
work=$root/.build/lk-component-linker/slots
mkdir -p "$work" "$result"
python3 "$root/tools/componentizer/component_link/test-slots.py" \
    --linker "${LK_LINKER:-$root/.build/lk-component-linker/link}" \
    --splitter "${LK_SPLITTER:-$root/.build/r-f696-route/unified-tools/split}" \
    --plugins "${LK_ROUTE_PLUGINS:-$root/.build/i-indirect}" \
    --build "$work" --out "$result/host" > "$result/host-control.log" 2>&1
gcc -O2 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
    -I "$root/kernel/tools/lib" -I "$root/kernel/include/uapi" \
    "$root/experiments/lk-component-linker/slot-runner.c" \
    "$root/.build/libbpf-syscall-probe/build/libbpf.a" -lelf -lz -lzstd \
    -o "$work/slot-runner" > "$result/runner-build.log" 2>&1
fs=$work/rootfs
mkdir -p "$fs/bin" "$fs/dev" "$fs/proc" "$fs/sys"
cp "$work/slot-runner" "$work/linked.o" "$result/host/entries.tsv" "$fs/"
cp /bin/busybox "$fs/bin/busybox"
ldd "$work/slot-runner" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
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
attempt=0
while [ "$attempt" -lt 150 ]; do
    source=$(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)
    case "$source" in tsc|hpet|acpi_pm|kvm-clock) break ;; esac
    /bin/busybox usleep 100000
    attempt=$((attempt + 1))
done
echo "LK_SLOT_CLOCK $(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
/slot-runner
status=$?
echo "LK_SLOT_CLOCK_END $(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
echo "LK_SLOT_GUEST_EXIT=$status"
/bin/busybox reboot -f
INIT
chmod +x "$fs/init"
(cd "$fs" && find . -print0 | cpio --null -o --format=newc 2> "$result/cpio.log") |
    gzip -1 > "$work/initramfs.gz"
# Own the small image copy so S can continue rebuilding its one cached variant.
cp "$image" "$work/bzImage"
sha256sum "$work/bzImage" > "$result/image.sha256"
clang --version > "$result/compiler.txt"
timeout 90 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G \
    -kernel "$work/bzImage" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
    > "$result/console.log" 2>&1
rg -q '^LK_SLOT_CPUS 4' "$result/console.log"
rg -q '^LK_SLOT_PASS' "$result/console.log"
rg -q '^LK_SLOT_GUEST_EXIT=0' "$result/console.log"
echo "LK_CPP_SLOTS_KVM_PASS $result"
