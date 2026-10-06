#!/bin/sh
# Diagnostic timing on the already-verified S image; no kernel/product build.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
result=${1:?raw result directory required}
work=$root/.build/tools/s-direct-slot
image=${2:-$work/bzImage}
mkdir -p "$result"
result=$(realpath "$result")
sha256sum "$image" > "$result/image.sha256"
clang --version > "$result/compiler.txt"
for count in 2048 4096; do
    clang -target bpf -mcpu=v3 -O2 -g -DS_SLOT_LINKED -DS_SLOT_LINKED_CALLS="$count" \
        -I "$root/experiments/s-composed-perf" \
        -c "$root/experiments/s-composed-perf/slot-program.bpf.c" \
        -o "$work/root/linked-$count.o"
    llvm-objdump -dr "$work/root/linked-$count.o" > "$result/linked-$count.disassembly.txt"
done
libbpf=${COMPOSED_LIBBPF_STATIC:-$root/.build/libbpf-syscall-probe/build/libbpf.a}
gcc -O2 -Wall -Wextra -Werror -pthread -D__EXPORTED_HEADERS__ \
    -I "$root/kernel/tools/lib" -I "$root/kernel/include/uapi" \
    "$root/experiments/s-composed-perf/slot-run.c" -o "$work/root/slot-run" \
    "$libbpf" -lelf -lz -lzstd > "$result/driver-build.log" 2>&1
cp "$work/root/init" "$work/init-correctness"
trap 'cp "$work/init-correctness" "$work/root/init"' EXIT
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev
echo "S_SLOT_KERNEL $(/bin/busybox uname -a)"
echo "S_SLOT_CLOCK $(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
# Keep printk from splitting batch records on the serial console. Retain the
# complete kernel log after sampling; clock watchdog behavior stays enabled.
/bin/busybox dmesg -n 1
/slot-run --timing
status=$?
echo "S_SLOT_CLOCK_END $(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
echo "S_SLOT_TIMING_GUEST_EXIT status=$status"
/bin/busybox dmesg
/bin/busybox sleep 2
/bin/busybox reboot -f
INIT
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) | gzip -1 > "$work/initramfs.gz"
set +e
flock /workspaces/.agent-state/locks/kvm.lock \
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2G \
    -kernel "$image" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0 clocksource=hpet' \
    -nographic -no-reboot > "$result/console.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" > "$result/qemu-exit.txt"
test "$status" -eq 0
rg -q '^S_SLOT_TIMING_GUEST_EXIT status=0' "$result/console.log"
rg -q '^S_SLOT_TIMING_PASS ' "$result/console.log"
python3 "$root/experiments/s-composed-perf/summarize-batches.py" "$result/console.log" > "$result/summary.txt"
cat "$result/summary.txt"
