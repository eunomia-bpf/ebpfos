#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
source=$(realpath "${1:?owned kernel snapshot required}")
output=$(realpath "${2:?reused kernel build directory required}")
result=${3:?raw result directory required}
mkdir -p "$result"
result=$(realpath "$result")
work=$root/.build/tools/s-direct-slot
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/proc" "$work/root/sys"
# Copy complete files; no source/IR text instrumentation or product generator.
for file in executor_root.c executor_root.h component_entry.c; do
    cmp -s "$root/kernel/kernel/ebpfos/$file" "$source/kernel/ebpfos/$file" ||
        cp "$root/kernel/kernel/ebpfos/$file" "$source/kernel/ebpfos/$file"
done
cmp -s "$root/kernel/include/linux/ebpfos_entry.h" "$source/include/linux/ebpfos_entry.h" ||
    cp "$root/kernel/include/linux/ebpfos_entry.h" "$source/include/linux/"
cmp -s "$root/experiments/s-composed-perf/slot-bench.c" "$work/slot-bench.c" ||
    cp "$root/experiments/s-composed-perf/slot-bench.c" "$work/"
printf '%s\n' 'obj-y := slot-bench.o' "ccflags-y := -I$root/experiments/s-composed-perf" > "$work/Makefile"
make -C "$source" O="$output" LLVM=1 M="$work" slot-bench.o > "$result/fixture-build.log" 2>&1
make -C "$source" O="$output" LLVM=1 -j4 \
    KBUILD_VMLINUX_OBJS="built-in.a lib/lib.a arch/x86/lib/lib.a $work/slot-bench.o" \
    bzImage > "$result/image-build.log" 2>&1
cp "$output/arch/x86/boot/bzImage" "$work/bzImage"
cp "$output/.config" "$result/kernel.config"
sha256sum "$work/bzImage" > "$result/image.sha256"
clang --version > "$result/compiler.txt"
for mode in provider linked hold next; do
    case "$mode" in
        provider) flags= ;;
        linked) flags=-DS_SLOT_LINKED ;;
        hold) flags=-DS_SLOT_HOLD_BODY ;;
        next) flags=-DS_SLOT_REPLACEMENT ;;
    esac
    clang -target bpf -mcpu=v3 -O2 -g $flags \
        -c "$root/experiments/s-composed-perf/slot-program.bpf.c" -o "$work/root/$mode.o"
    llvm-objdump -dr "$work/root/$mode.o" > "$result/$mode.disassembly.txt"
done
libbpf=${COMPOSED_LIBBPF_STATIC:-$root/.build/libbpf-syscall-probe/build/libbpf.a}
test -f "$libbpf"
gcc -O2 -Wall -Wextra -Werror -pthread -D__EXPORTED_HEADERS__ \
    -I "$root/kernel/tools/lib" -I "$root/kernel/include/uapi" \
    "$root/experiments/s-composed-perf/slot-run.c" -o "$work/root/slot-run" \
    "$libbpf" -lelf -lz -lzstd > "$result/driver-build.log" 2>&1
cp /bin/busybox "$work/root/bin/busybox"
ldd "$work/root/slot-run" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
    mkdir -p "$work/root$(dirname "$lib")"
    cp -L "$lib" "$work/root$lib"
done
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
# Timing uses the kernel's selected clock without disabling its watchdog.
/bin/busybox sleep 3
echo "S_SLOT_CLOCK $(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
/slot-run
status=$?
echo "S_SLOT_CLOCK_END $(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)"
echo "S_SLOT_GUEST_EXIT status=$status"
/bin/busybox reboot -f
INIT
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) \
    | gzip -1 > "$work/initramfs.gz"
set +e
timeout 150 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G \
    -kernel "$work/bzImage" -initrd "$work/initramfs.gz" \
    -append "console=ttyS0 panic=-1 kunit.enable=0 ${S_KERNEL_APPEND:-}" \
    -nographic -no-reboot > "$result/console.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" > "$result/qemu-exit.txt"
test "$status" -eq 0
grep -q '^S_SLOT_GUEST_EXIT status=0' "$result/console.log"
grep -q '^S_SLOT_PASS' "$result/console.log"
python3 "$root/experiments/s-composed-perf/summarize-slot.py" "$result/console.log" \
    > "$result/summary.txt"
cat "$result/summary.txt"
