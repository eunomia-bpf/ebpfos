#!/bin/sh
# Test orchestration using cached compiler-emitted providers and bridges.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
result=${1:?raw result directory required}
mkdir -p "$result"
result=$(realpath "$result")
work=$root/.build/tools/s-direct-slot
gcc -O2 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ -I "$root/kernel/tools/lib" \
    -I "$root/kernel/include/uapi" "$root/experiments/s-composed-perf/aggregate-result-run.c" \
    -o "$work/root/aggregate-result-run" "$root/.build/libbpf-syscall-probe/build/libbpf.a" \
    -lelf -lz -lzstd > "$result/driver-build.log" 2>&1
sha256sum "$work/bzImage" "$work/root/result-"*.o "$work/root/aggregate-result-run" \
    "$work/compiler/route_entry.so" "$work/compiler/route_binding.so" \
    "$work/compiler/route_publish.so" "$work/aggregate-native.bc" \
    "$work/aggregate-bootstrap.btf" > "$result/identities.sha256"
cp "$work/root/init" "$work/aggregate-init-previous"
trap 'cp "$work/aggregate-init-previous" "$work/root/init"' EXIT
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox dmesg -n 1
echo "S_RESULT_KERNEL $(/bin/busybox uname -a)"
echo "S_RESULT_CLOCK $(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
/aggregate-result-run $(/bin/busybox cat /aggregate-roles)
status=$?
echo "S_RESULT_CLOCK_END $(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
echo "S_RESULT_GUEST_EXIT status=$status"
/bin/busybox dmesg
/bin/busybox sleep 2
/bin/busybox reboot -f
INIT
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) | gzip -1 > "$work/initramfs.gz"
set +e
flock /workspaces/.agent-state/locks/kvm.lock \
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2G \
    -kernel "$work/bzImage" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0 clocksource=hpet' \
    -nographic -no-reboot > "$result/console.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" > "$result/qemu-exit.txt"
test "$status" -eq 0
rg -q '^S_RESULT_GUEST_EXIT status=0' "$result/console.log"
rg -q '^S_RESULT_PASS ' "$result/console.log"
python3 "$root/experiments/s-composed-perf/summarize-aggregate-result.py" "$result/console.log" > "$result/timing.txt"
rg '^S_RESULT_(PASS|TIMING_PASS|GUEST_EXIT)' "$result/console.log"
cat "$result/timing.txt"
