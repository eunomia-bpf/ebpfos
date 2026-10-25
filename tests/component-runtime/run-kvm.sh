#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output directory required}
result=${2:?result directory required}
mkdir -p "$result/root/bin" "$result/root/dev"
cc -std=c11 -O2 -static -Wall -Wextra -Werror -pthread \
	-I"$root/runtime/link/include" "$root/tests/component-runtime/test-control.c" \
	"$root/runtime/link/ebpfos_runtime.c" -o "$result/root/bin/test-control"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$result/root/bin/guest-debug-exit"
cp /bin/busybox "$result/root/bin/busybox"
cat >"$result/root/init" <<'EOF'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox dmesg -n 1 2>/dev/null || true
/bin/test-control
status=$?
sync
/bin/guest-debug-exit "$status"
/bin/busybox poweroff -f
EOF
chmod +x "$result/root/init"
(cd "$result/root" && find . -print0 | cpio --null -o --format=newc) \
	| gzip -9 >"$result/initramfs.gz"
set +e
python3 "$root/tools/kvm_guest.py" --timeout 90 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$kernel_out/arch/x86/boot/bzImage" -initrd "$result/initramfs.gz" \
	-append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
	>"$result/console.log" 2>&1
qemu_status=$?
set -e
if ! grep -Fq 'COMPONENT_RUNTIME_CONTROL_PASS calls=100000 mixed=0 rollback=1 stateless=1 epoch_gap=1 partial_export_released=1 resume_failure=1 partial_quiesce_reopened=1 candidate_abort=6' \
	"$result/console.log" || [ "$qemu_status" -ne 1 ]; then
	printf 'COMPONENT_RUNTIME_CONTROL_KVM_FAIL qemu_status=%s\n' "$qemu_status"
	tail -40 "$result/console.log"
	exit 1
fi
printf 'COMPONENT_RUNTIME_CONTROL_KVM_PASS console=%s\n' "$result/console.log"
