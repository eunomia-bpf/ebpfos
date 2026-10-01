#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_image=${1:?usage: run-kvm.sh KERNEL_BZIMAGE [baseline|driver|export] [DRIVER|VMLINUX]}
mode=${2:-baseline}
case "$mode" in baseline|routed-linux|driver|export) ;; *) exit 2 ;; esac
if [ "$mode" = driver ]; then test -x "${3:?driver executable required}"; fi
if [ "$mode" = export ]; then test -s "${3:?vmlinux with BTF required}"; fi
test -r /dev/kvm
test -s "$kernel_image"
for tool in cc cpio gzip qemu-system-x86_64 timeout; do command -v "$tool" >/dev/null; done
run="$root/results/e3-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$run/root/bin" "$run/root/dev" "$run/root/proc" "$run/root/sys" "$run/root/opt"
nice -n 10 make -C "$root/kernel" O="$root/.build/kernel-K-substrate" headers_install \
	INSTALL_HDR_PATH="$run/headers" >"$run/headers-install.log" 2>&1
cc -O2 -static -Wall -Wextra -Werror -I"$run/headers/include" \
	"$root/experiments/e3-replace/oracle.c" -o "$run/root/bin/oracle"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$run/root/bin/guest-debug-exit"
cp /bin/busybox "$run/root/bin/busybox"
if [ "$mode" = driver ]; then
	cp "$3" "$run/root/bin/cutover-driver"
	arguments='--driver /bin/cutover-driver'
elif [ "$mode" = export ]; then
	"$root/kernel/tools/bpf/bpftool/bpftool" btf dump file "$3" format c \
		>"$run/vmlinux.h"
	clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
		-I"$run" -I"$root/.build/kernel-K-substrate/tools/bpf/resolve_btfids/libbpf/include" \
		-I"$root/kernel/tools/lib" -I/usr/include/x86_64-linux-gnu \
		-Wall -Wextra -Werror -Wno-missing-declarations \
		-Wno-unused-parameter -c "$root/experiments/e3-replace/export-pipe.bpf.c" \
		-o "$run/root/opt/export-pipe.bpf.o"
	cc -O2 -static -Wall -Wextra -Werror \
		-I"$root/kernel/tools/lib" \
		-I"$root/.build/kernel-K-substrate/tools/bpf/resolve_btfids/libbpf/include" \
		"$root/experiments/e3-replace/export-load.c" \
		"$root/experiments/e3-replace/linux-pipe-export.c" \
		"$root/kernel/tools/bpf/bpftool/libbpf/libbpf.a" \
		-lelf -lz -lzstd -o "$run/root/bin/export-load"
	guest_command=/bin/export-load
else
	arguments="--$mode"
fi
if [ "$mode" != export ]; then guest_command="/bin/oracle $arguments"; fi
cat >"$run/root/init" <<EOF
#!/bin/busybox sh
if ! /bin/busybox mount -t proc proc /proc; then
	echo E3_GUEST_PROC_UNAVAILABLE
	/bin/guest-debug-exit 2
fi
/bin/busybox mount -t sysfs sysfs /sys 2>/dev/null || true
/bin/busybox mount -t devtmpfs devtmpfs /dev 2>/dev/null || true
/bin/busybox dmesg -n 1 2>/dev/null || true
$guest_command
status=\$?
/bin/guest-debug-exit "\$status"
/bin/busybox poweroff -f
EOF
chmod +x "$run/root/init"
(cd "$run/root" && find . -print0 | cpio --null -o --format=newc) 2>"$run/cpio.log" | \
	gzip -9 >"$run/initramfs.gz"
{
	printf 'source_commit=%s\n' "$(git -C "$root" rev-parse HEAD)"
	printf 'kernel_commit=%s\n' "$(git -C "$root/kernel" rev-parse HEAD)"
	printf 'kernel_image=%s\n' "$kernel_image"
	sha256sum "$kernel_image" "$run/root/bin/oracle" "$run/initramfs.gz"
	printf 'mode=%s\ncpus=4\nram_mib=1024\n' "$mode"
	if [ "$mode" = export ]; then clang --version | head -1; fi
} >"$run/provenance.txt"
set +e
timeout 90 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$kernel_image" -initrd "$run/initramfs.gz" \
	-append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
	>"$run/console.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" >"$run/qemu.exit"
cat "$run/console.log"
printf 'result_dir=%s qemu_status=%s\n' "$run" "$status"
if [ "$mode" = export ]; then
	grep -q 'E3_EXPORT_TRACE valid=1' "$run/console.log"
	grep -q 'E3_EXPORT_BYTES_PASS length=1 source_unchanged=1' "$run/console.log"
else
	grep -q 'STREAM mode=.*result=PASS' "$run/console.log"
fi
test "$status" -eq 1
