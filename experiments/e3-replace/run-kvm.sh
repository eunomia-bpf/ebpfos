#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_image=${1:?usage: run-kvm.sh KERNEL_BZIMAGE [baseline|driver] [DRIVER]}
mode=${2:-baseline}
case "$mode" in baseline|driver) ;; *) exit 2 ;; esac
if [ "$mode" = driver ]; then test -x "${3:?driver executable required}"; fi
test -r /dev/kvm
test -s "$kernel_image"
for tool in cc cpio gzip qemu-system-x86_64 timeout; do command -v "$tool" >/dev/null; done
run="$root/results/e3-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$run/root/bin" "$run/root/dev" "$run/root/proc"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/experiments/e3-replace/oracle.c" -o "$run/root/bin/oracle"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$run/root/bin/guest-debug-exit"
cp /bin/busybox "$run/root/bin/busybox"
if [ "$mode" = driver ]; then
	cp "$3" "$run/root/bin/cutover-driver"
	arguments='--driver /bin/cutover-driver'
else
	arguments=--baseline
fi
cat >"$run/root/init" <<EOF
#!/bin/busybox sh
if ! /bin/busybox mount -t proc proc /proc; then
	echo E3_GUEST_PROC_UNAVAILABLE
	/bin/guest-debug-exit 2
fi
/bin/busybox mount -t devtmpfs devtmpfs /dev 2>/dev/null || true
/bin/busybox dmesg -n 1 2>/dev/null || true
/bin/oracle $arguments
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
grep -q 'STREAM mode=.*result=PASS' "$run/console.log"
test "$status" -eq 1
