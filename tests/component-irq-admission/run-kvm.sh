#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output directory required}
kernel_out=$(CDPATH='' cd -- "$kernel_out" && pwd)
result=${2:?result directory required}
mkdir -p "$result"
result=$(CDPATH='' cd -- "$result" && pwd)
work=$(mktemp -d "$result/work.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/irq" "$work/module"
clang -target bpf -O2 -g -D__TARGET_ARCH_x86 -Wall -Wextra -Werror \
	-c "$root/tests/component-irq-admission/provider.bpf.c" \
	-o "$work/root/opt/irq/provider.bpf.o"
clang -target bpf -O2 -g -D__TARGET_ARCH_x86 -Wall -Wextra -Werror \
	-c "$root/tests/component-irq-admission/import-fault.bpf.c" \
	-o "$work/root/opt/irq/import-fault.bpf.o"
cc -std=gnu11 -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$root/tests/component-irq-admission/runner.c" \
	"$root/cmd/ebpfos-elf.c" \
	-o "$work/root/bin/runner"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$work/root/bin/guest-debug-exit"
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$root/runtime/include" -I"$root/kernel/include/uapi" \
	"$root/cmd/ebpfosctl.c" "$root/runtime/ebpfos_control.c" \
	-o "$work/root/bin/ebpfosctl"
for name in irq_test irq_gate irq_resume irq_rollback irq_stream; do
	cp "$root/tests/component-irq-admission/irq-test-module.c" \
		"$work/module/$name.c"
done
printf 'obj-m += irq_test.o irq_gate.o irq_resume.o irq_rollback.o irq_stream.o\n' > "$work/module/Makefile"
# The bzImage-only build emits vmlinux.symvers, not Module.symvers.
cp "$kernel_out/vmlinux.symvers" "$kernel_out/Module.symvers"
nice -n 10 make -C "$root/kernel" O="$kernel_out" M="$work/module" -j4 \
	modules > "$result/module-build.log" 2>&1
cp "$work/module/"*.ko "$work/root/opt/irq/"
cp /bin/busybox "$work/root/bin/busybox"
cat > "$work/root/opt/irq/gate-check.sh" <<'GATE'
#!/bin/busybox sh
set -e
/bin/busybox insmod /opt/irq/irq_gate.ko expect_closed=1
/bin/busybox usleep 50000
GATE
chmod +x "$work/root/opt/irq/gate-check.sh"
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox dmesg -n 1 2>/dev/null || true
/bin/runner
status=$?
if [ "$status" -eq 0 ]; then
	/bin/busybox insmod /opt/irq/irq_test.ko
	status=$?
	if [ "$status" -eq 0 ]; then
		/bin/busybox dmesg | /bin/busybox grep -F 'COMPONENT_IRQ_ROUTE_PASS hardirq=1 epoch=1 status=8'
		status=$?
	fi
fi
if [ "$status" -eq 0 ]; then
	/bin/busybox insmod /opt/irq/irq_stream.ko stream=1
	status=$?
fi
if [ "$status" -eq 0 ]; then
	/bin/busybox usleep 50000
	/bin/ebpfosctl gate-run 0x49525141444d4954 1 \
		/opt/irq/gate-check.sh
	status=$?
	if [ "$status" -eq 0 ]; then
		/bin/busybox dmesg | /bin/busybox grep -F 'COMPONENT_IRQ_GATE_PASS hardirq=1 error=-11'
		status=$?
	fi
fi
if [ "$status" -eq 0 ]; then
	/bin/ebpfosctl gate-run 0x49525141444d4954 1 /bin/runner replace
	status=$?
fi
if [ "$status" -eq 0 ]; then
	/bin/busybox insmod /opt/irq/irq_resume.ko \
		expected_epoch=2 expected_status=9
	status=$?
	if [ "$status" -eq 0 ]; then
		/bin/busybox dmesg | /bin/busybox grep -F 'COMPONENT_IRQ_ROUTE_PASS hardirq=1 epoch=2 status=9'
		status=$?
	fi
fi
if [ "$status" -eq 0 ]; then
	/bin/busybox usleep 50000
	/bin/ebpfosctl gate-run 0x49525141444d4954 2 /bin/runner fault
	status=$?
fi
if [ "$status" -eq 0 ]; then
	/bin/busybox insmod /opt/irq/irq_rollback.ko \
		expected_epoch=2 expected_status=9
	status=$?
	if [ "$status" -eq 0 ]; then
		/bin/busybox dmesg | /bin/busybox grep -F 'COMPONENT_IRQ_ROUTE_PASS hardirq=1 epoch=2 status=9'
		status=$?
	fi
fi
if [ "$status" -eq 0 ]; then
	/bin/busybox usleep 200000
	/bin/busybox rmmod irq_stream
	status=$?
	if [ "$status" -eq 0 ]; then
		/bin/busybox dmesg | /bin/busybox grep -F 'COMPONENT_IRQ_STREAM_PASS'
		status=$?
	fi
fi
if [ "$status" -ne 0 ]; then
	/bin/busybox dmesg
fi
sync
/bin/guest-debug-exit "$status"
/bin/busybox poweroff -f
INIT
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) \
	| gzip -9 > "$work/initramfs.gz"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$kernel_out/arch/x86/boot/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
	> "$result/console.log" 2>&1
qemu_status=$?
set -e
if [ "$qemu_status" -ne 1 ] ||
   ! grep -Fq 'COMPONENT_IRQ_ADMISSION_PASS' "$result/console.log" ||
   ! grep -Fq 'COMPONENT_IRQ_ROUTE_PASS hardirq=1 epoch=1 status=8' "$result/console.log" ||
   ! grep -Fq 'COMPONENT_IRQ_GATE_PASS hardirq=1 error=-11' "$result/console.log" ||
   ! grep -Fq 'COMPONENT_IRQ_REPLACE_PASS epoch=2' "$result/console.log" ||
   ! grep -Fq 'COMPONENT_IRQ_IMPORT_FAULT_PASS epoch=2 candidate=V3' "$result/console.log" ||
   ! grep -Fq 'COMPONENT_IRQ_STREAM_PASS' "$result/console.log" ||
   ! grep -Fq 'COMPONENT_IRQ_ROUTE_PASS hardirq=1 epoch=2 status=9' "$result/console.log"; then
	tail -80 "$result/console.log"
	printf 'COMPONENT_IRQ_ADMISSION_KVM_FAIL qemu_status=%s\n' "$qemu_status"
	exit 1
fi
printf 'COMPONENT_IRQ_ADMISSION_KVM_PASS console=%s\n' "$result/console.log"
