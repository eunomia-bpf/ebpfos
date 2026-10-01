#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:-"$root/.build/kernel-K-substrate"}
test -r /dev/kvm
test -s "$kernel_out/arch/x86/boot/bzImage"
test -s "$kernel_out/vmlinux"
run="$root/results/e3-provider-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$run/root/bin" "$run/root/opt/e3" "$run/root/dev" \
	"$run/root/proc" "$run/root/sys"
nice -n 10 make -C "$root/kernel" O="$kernel_out" headers_install \
	INSTALL_HDR_PATH="$run/headers" >"$run/headers-install.log" 2>&1
clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
	-I"$root/.build/kernel-K-substrate/tools/bpf/resolve_btfids/libbpf/include" \
	-I"$root/kernel/tools/lib" -I/usr/include/x86_64-linux-gnu \
	-Wall -Wextra -Werror \
	-c "$root/experiments/e3-replace/pipe-route-v1.bpf.c" \
	-o "$run/root/opt/e3/pipe-route-v1.bpf.o"
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$root/cmd" -I"$run/headers/include" \
	"$root/experiments/e3-replace/provider-load.c" \
	"$root/cmd/ebpfos-elf.c" "$root/cmd/ebpfos-sha256.c" \
	-o "$run/root/bin/provider-load"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$run/root/bin/guest-debug-exit"
PYTHONPATH="$root/tests/component-call-execution" python3 -c \
	'import package,sys; open(sys.argv[1],"wb").write(package.policy())' \
	"$run/root/opt/e3/policy.bin"
cp /bin/busybox "$run/root/bin/busybox"
cat >"$run/root/init" <<EOF
#!/bin/busybox sh
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys 2>/dev/null || true
/bin/busybox mount -t devtmpfs devtmpfs /dev 2>/dev/null || true
/bin/provider-load
status=\$?
/bin/guest-debug-exit "\$status"
EOF
chmod +x "$run/root/init"
(cd "$run/root" && find . -print0 | cpio --null -o --format=newc) \
	2>"$run/cpio.log" | gzip -9 >"$run/initramfs.gz"
{
	printf 'source_commit=%s\n' "$(git -C "$root" rev-parse HEAD)"
	printf 'kernel_commit=%s\n' "$(git -C "$root/kernel" rev-parse HEAD)"
	sha256sum "$kernel_out/arch/x86/boot/bzImage" \
		"$run/root/opt/e3/pipe-route-v1.bpf.o" "$run/initramfs.gz"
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
grep -q 'E3_PROVIDER_LOAD_PASS' "$run/console.log"
test "$status" -eq 1
