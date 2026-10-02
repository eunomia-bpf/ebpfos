#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output directory required}
result=${2:?result directory required}
mkdir -p "$result"
work=$(mktemp -d "$result/work.XXXXXX")
mkdir -p "$work/root/bin" "$work/root/dev"
cc -std=gnu11 -O2 -static -pthread -Wall -Wextra -Werror \
	-D__EXPORTED_HEADERS__ -I"$root/kernel/include/uapi" \
	"$root/tests/component-native-drain/runner.c" -o "$work/root/bin/runner"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$work/root/bin/guest-debug-exit"
cp /bin/busybox "$work/root/bin/busybox"
cat >"$work/root/init" <<'EOF'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox dmesg -n 1 2>/dev/null || true
/bin/runner
status=$?
sync
/bin/guest-debug-exit "$status"
/bin/busybox poweroff -f
EOF
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) \
	| gzip -9 >"$work/initramfs.gz"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$kernel_out/arch/x86/boot/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
	>"$result/console.log" 2>&1
qemu_status=$?
set -e
if ! grep -Fq 'NATIVE_DRAIN_PASS first=A second=B entries=2 waited=1' \
	"$result/console.log" ||
	! grep -Fq 'NATIVE_STATE_ROLLBACK_PASS buffered=1 restored=B gates=3' \
	"$result/console.log" || [ "$qemu_status" -ne 1 ]; then
	tail -60 "$result/console.log"
	printf 'NATIVE_DRAIN_KVM_FAIL qemu_status=%s\n' "$qemu_status"
	exit 1
fi
printf 'NATIVE_DRAIN_KVM_PASS console=%s\n' "$result/console.log"
