#!/bin/sh
# SPDX-License-Identifier: MIT
# Run the source method emitted by P's LLVM pass with the existing kfifo probe.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
method_ir=$(realpath "${1:?lowered source method IR required}")
kernel_out=$(realpath "${2:?kernel build required}")
result=$(realpath -m "${3:?result directory required}")
llvm=${4:-19}
case "$llvm" in 18|19) ;; *) printf 'LLVM version must be 18 or 19\n' >&2; exit 2 ;; esac
mkdir -p "$result/root/bin" "$result/root/dev" "$result/root/opt/kfifo" "$result/loader"

for file in ebpfos-elf.c ebpfos-elf.h ebpfos-sha256.c ebpfos-sha256.h; do
	git -C "$root" show "59f89c7:cmd/$file" > "$result/loader/$file"
done
clang-"$llvm" -target bpf -O2 -g -fshort-wchar \
	-fno-delete-null-pointer-checks -fno-builtin-wcslen -S -emit-llvm \
	"$root/experiments/kfifo-bsr-lowering/init_probe.bpf.c" \
	-o "$result/wrapper.ll"
llvm-extract-"$llvm" --func=__kfifo_init -S "$method_ir" -o "$result/method.ll"
llvm-link-"$llvm" -S "$result/wrapper.ll" "$result/method.ll" -o "$result/linked.ll"
opt-"$llvm" -inline-threshold=10000 -passes='default<O2>' -S \
	"$result/linked.ll" -o "$result/final.ll"
if grep -q 'call.*@__kfifo_init' "$result/final.ll"; then
	printf 'source method was not inlined\n' >&2
	exit 1
fi
if grep -q 'bsrl|bsrq' "$result/final.ll"; then
	printf 'x86 bit-scan asm remains in BPF IR\n' >&2
	exit 1
fi
llc-"$llvm" -march=bpf -filetype=obj "$result/final.ll" \
	-o "$result/root/opt/kfifo/init.bpf.o"
cc -std=gnu11 -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$result/loader" -I"$root/kernel/include/uapi" \
	"$root/experiments/kfifo-bsr-lowering/init_runner.c" \
	"$result/loader/ebpfos-elf.c" "$result/loader/ebpfos-sha256.c" \
	-o "$result/root/bin/runner"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$result/root/bin/guest-debug-exit"
cp /bin/busybox "$result/root/bin/busybox"
cat > "$result/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/runner
status=$?
sync
/bin/guest-debug-exit "$status"
/bin/busybox poweroff -f
INIT
chmod +x "$result/root/init"
(cd "$result/root" && find . -print0 | cpio --null -o --format=newc --quiet) \
	| gzip -9 > "$result/initramfs.gz"
sha256sum "$kernel_out/arch/x86/boot/bzImage" "$method_ir" \
	"$result/final.ll" "$result/root/opt/kfifo/init.bpf.o" \
	> "$result/identity.txt"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$kernel_out/arch/x86/boot/bzImage" -initrd "$result/initramfs.gz" \
	-append 'console=ttyS0 loglevel=0 panic=-1 kunit.enable=0' \
	-nographic -no-reboot > "$result/console.log" 2>&1
status=$?
set -e
grep 'KFIFO_BSR' "$result/console.log" > "$result/summary.txt" || true
printf 'qemu_status=%s\n' "$status" >> "$result/summary.txt"
cat "$result/summary.txt"
test "$status" -eq 1
grep -q 'KFIFO_BSR_EXEC_PASS' "$result/console.log"
