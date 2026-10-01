#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:-"$root/.build/e3-demo1-kernel"}
test -r /dev/kvm
test -s "$kernel_out/arch/x86/boot/bzImage"
run="$root/results/e3-dl-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$run/root/bin" "$run/root/opt/e3" "$run/root/dev" "$run/root/proc" "$run/root/sys" "$run/root/mnt"
clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
	-I"$kernel_out/tools/bpf/resolve_btfids/libbpf/include" \
	-I"$root/kernel/tools/lib" -I/usr/include/x86_64-linux-gnu \
	-Wall -Wextra -Werror -Wno-unused-parameter \
	-c "$root/experiments/e3-replace/dl-count.bpf.c" \
	-o "$run/root/opt/e3/dl-count.bpf.o"
cc -O2 -static -Wall -Wextra -Werror -I"$root/kernel/tools/lib" \
	-I"$kernel_out/tools/bpf/resolve_btfids/libbpf/include" \
	"$root/experiments/e3-replace/dl-count.c" \
	"$root/experiments/e3-replace/dl-count-test.c" \
	"$root/kernel/tools/bpf/bpftool/libbpf/libbpf.a" \
	-lelf -lz -lzstd -o "$run/root/bin/dl-count-test"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$run/root/bin/guest-debug-exit"
cp /bin/busybox "$run/root/bin/busybox"
cat >"$run/root/init" <<'EOF'
#!/bin/busybox sh
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys 2>/dev/null || true
/bin/busybox mount -t devtmpfs devtmpfs /dev 2>/dev/null || true
/bin/busybox dmesg -n 1 2>/dev/null || true
/bin/dl-count-test
status=$?
/bin/guest-debug-exit "$status"
EOF
chmod +x "$run/root/init"
(cd "$run/root" && find . -print0 | cpio --null -o --format=newc) \
	2>"$run/cpio.log" | gzip -9 >"$run/initramfs.gz"
{
	printf 'source_commit=%s\nkernel_commit=%s\n' \
		"$(git -C "$root" rev-parse HEAD)" \
		"$(git -C "$root/kernel" rev-parse HEAD)"
	sha256sum "$kernel_out/arch/x86/boot/bzImage" \
		"$run/root/opt/e3/dl-count.bpf.o" "$run/initramfs.gz"
	printf 'cpus=4\nram_mib=1024\n'
} >"$run/provenance.txt"
set +e
timeout 90 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$kernel_out/arch/x86/boot/bzImage" -initrd "$run/initramfs.gz" \
	-append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
	>"$run/console.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" >"$run/qemu.exit"
cat "$run/console.log"
printf 'result_dir=%s qemu_status=%s\n' "$run" "$status"
test "$status" -eq 1
