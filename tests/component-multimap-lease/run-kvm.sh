#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output directory required}
result=${2:?result directory required}
mkdir -p "$result"
work=$(mktemp -d "$result/work.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/multimap"
clang -target bpf -O2 -g -D__TARGET_ARCH_x86 -Wall -Wextra -Werror \
	-c "$root/tests/component-multimap-lease/provider.bpf.c" \
	-o "$work/root/opt/multimap/provider.bpf.o"
cc -std=gnu11 -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$root/tests/component-multimap-lease/runner.c" \
	"$root/cmd/ebpfos-elf.c" \
	-o "$work/root/bin/runner"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$work/root/bin/guest-debug-exit"
cp /bin/busybox "$work/root/bin/busybox"
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox dmesg -n 1 2>/dev/null || true
/bin/runner
status=$?
sync
/bin/guest-debug-exit "$status"
/bin/busybox poweroff -f
INIT
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) \
	| gzip -9 > "$work/initramfs.gz"
set +e
python3 "$root/tools/kvm_guest.py" --timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$kernel_out/arch/x86/boot/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
	> "$result/console.log" 2>&1
qemu_status=$?
set -e
if [ "$qemu_status" -ne 1 ] ||
   ! grep -Fq 'COMPONENT_MULTIMAP_LEASE_PASS maps=2' "$result/console.log"; then
	tail -80 "$result/console.log"
	printf 'COMPONENT_MULTIMAP_LEASE_KVM_FAIL qemu_status=%s\n' "$qemu_status"
	exit 1
fi
printf 'COMPONENT_MULTIMAP_LEASE_KVM_PASS console=%s\n' "$result/console.log"
