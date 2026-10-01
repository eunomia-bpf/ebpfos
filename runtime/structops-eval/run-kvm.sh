#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output directory required}
run=${2:?result directory required}
mkdir -p "$run/root/bin" "$run/root/dev" "$run/root/sys" "$run/root/opt/structops"
run=$(CDPATH='' cd -- "$run" && pwd)
bpftool="$root/kernel/tools/bpf/bpftool/bpftool"
"$bpftool" btf dump file "$kernel_out/vmlinux" format raw > "$run/btf.raw"
"$bpftool" btf dump file "$kernel_out/vmlinux" format c > "$run/vmlinux.h"
python3 "$root/runtime/structops-eval/generate.py" \
    --raw "$run/btf.raw" --header "$run/vmlinux.h" --output "$run/generated"
for type in file_operations net_device_ops; do
    clang -target bpf -O2 -g -Wno-missing-declarations -I "$run" \
        -c "$run/generated/$type.bpf.c" \
        -o "$run/root/opt/structops/$type.bpf.o" \
        > "$run/$type.compile.log" 2>&1
done
cc -O2 -static -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
    "$root/runtime/structops-eval/probe.c" \
    "$root/kernel/tools/bpf/bpftool/libbpf/libbpf.a" \
    -lelf -lz -lzstd -o "$run/root/bin/probe"
cc -O2 -static -Wall -Wextra -Werror \
    "$root/tests/component-call-execution/guest-debug-exit.c" \
    -o "$run/root/bin/guest-debug-exit"
cp /bin/busybox "$run/root/bin/busybox"
cat > "$run/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox dmesg -n 1 2>/dev/null || true
/bin/probe
status=$?
sync
/bin/guest-debug-exit "$status"
INIT
chmod +x "$run/root/init"
(cd "$run/root" && find . -print0 | cpio --null -o --format=newc) \
    | gzip -1 > "$run/initramfs.gz"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
    -device isa-debug-exit,iobase=0xf4,iosize=0x01 \
    -kernel "$kernel_out/arch/x86/boot/bzImage" -initrd "$run/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
    > "$run/console.log" 2>&1
qemu_status=$?
set -e
if [ "$qemu_status" -ne 1 ] ||
   ! grep -Fq 'STRUCTOPS_UNREGISTERED_PASS targets=2' "$run/console.log"; then
    tail -80 "$run/console.log"
    printf 'STRUCTOPS_KVM_FAIL qemu_status=%s\n' "$qemu_status"
    exit 1
fi
printf 'STRUCTOPS_KVM_PASS console=%s\n' "$run/console.log"
