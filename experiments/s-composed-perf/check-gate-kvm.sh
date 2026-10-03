#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
source=$(realpath "${1:?saved kernel source required}")
build=$(realpath "${2:?reused kernel build required}")
result=${3:?raw result directory required}
mkdir -p "$result"
result=$(realpath "$result")
work=$root/.build/tools/s-gate-regression
mkdir -p "$work/root/bin" "$work/root/dev"
cp "$root/experiments/s-composed-perf/gate-regression.c" "$work/gate-regression.c"
printf '%s\n' 'obj-y := gate-regression.o' \
    "ccflags-y := -I$source/kernel/ebpfos" > "$work/Makefile"
make -C "$source" O="$build" LLVM=1 M="$work" gate-regression.o \
    > "$result/fixture-build.log" 2>&1
objects=${S_KERNEL_LINK_OBJECTS:-'built-in.a lib/lib.a arch/x86/lib/lib.a'}
make -C "$source" O="$build" LLVM=1 -j4 \
    KBUILD_VMLINUX_OBJS="$objects $work/gate-regression.o" bzImage \
    > "$result/image-build.log" 2>&1
cp "$source/kernel/ebpfos/component_graph.c" "$result/component-graph.c"
cp "$build/.config" "$result/kernel.config"
sha256sum "$build/arch/x86/boot/bzImage" > "$result/image.sha256"
cp /bin/busybox "$work/root/bin/busybox"
cc -O2 -static -Wall -Wextra -Werror \
    "$root/tests/component-call-execution/guest-debug-exit.c" \
    -o "$work/root/bin/guest-debug-exit"
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox dmesg | /bin/busybox grep -F S_GATE_DRAIN_
/bin/busybox dmesg | /bin/busybox grep -Fq 'S_GATE_DRAIN_PASS normal=16 aborted_pending=16'
status=$?
/bin/guest-debug-exit "$status"
/bin/busybox poweroff -f
INIT
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) \
    | gzip -1 > "$work/initramfs.gz"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
    -device isa-debug-exit,iobase=0xf4,iosize=0x01 \
    -kernel "$build/arch/x86/boot/bzImage" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
    > "$result/console.log" 2>&1
status=$?
set -e
if [ "$status" -ne 1 ] ||
   ! grep -Fq 'S_GATE_DRAIN_PASS normal=16 aborted_pending=16' "$result/console.log"; then
    tail -30 "$result/console.log"
    printf 'S_GATE_DRAIN_KVM_FAIL qemu_status=%s\n' "$status"
    exit 1
fi
printf 'S_GATE_DRAIN_KVM_PASS console=%s\n' "$result/console.log"
