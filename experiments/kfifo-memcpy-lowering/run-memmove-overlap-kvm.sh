#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output directory required}
result=$(realpath -m "${2:?result directory required}")
source_mode=${3:-map}
case "$source_mode" in
	map) source_flag= ;;
	stack) source_flag=-DSTACK_SOURCE ;;
	*) printf 'unsupported source mode: %s\n' "$source_mode" >&2; exit 2 ;;
esac
mkdir -p "$result"
work=$(mktemp -d "$result/work.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/memmove"

loader_commit=59f89c7
mkdir -p "$result/loader"
for file in ebpfos-elf.c ebpfos-elf.h ebpfos-sha256.c ebpfos-sha256.h; do
	git -C "$root" show "$loader_commit:cmd/$file" > "$result/loader/$file"
done
printf 'loader_commit=%s\n' "$loader_commit" > "$result/loader-source.txt"
clang++-19 -std=c++17 -fPIC -shared -O2 \
	$(llvm-config-19 --cxxflags) \
	"$root/experiments/kfifo-memcpy-lowering/expand_memcpy.cpp" \
	-o "$result/expand_memcpy.so" \
	$(llvm-config-19 --ldflags --libs core passes support)
clang-19 -target bpf -O2 -g $source_flag -S -emit-llvm \
	"$root/experiments/kfifo-memcpy-lowering/memmove_overlap.bpf.c" \
	-o "$result/original.ll"
if [ "$source_mode" = stack ]; then
	grep -q 'call void @llvm.memcpy' "$result/original.ll"
	copy_pass=expand-dynamic-memcpy
else
	grep -q 'call void @llvm.memmove' "$result/original.ll"
	copy_pass=expand-dynamic-memmove
fi
opt-19 -load-pass-plugin="$result/expand_memcpy.so" \
	-passes="$copy_pass" -S "$result/original.ll" \
	-o "$result/expanded.ll"
if grep -q 'call void @llvm.memmove|call void @llvm.memcpy' "$result/expanded.ll"; then
	printf 'dynamic copy intrinsic remained after lowering\n' >&2
	exit 1
fi
llvm-as-19 "$result/expanded.ll" -o "$result/expanded.bc"
llc-19 -march=bpf -filetype=obj "$result/expanded.ll" \
	-o "$result/overlap.raw.o" > "$result/codegen.log" 2>&1
llvm-objcopy-19 --remove-section=.export_symbol \
	--remove-section=.rel.export_symbol \
	"$result/overlap.raw.o" "$work/root/opt/memmove/overlap.bpf.o"
cc -std=gnu11 -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	$source_flag \
	-I"$result/loader" -I"$root/kernel/include/uapi" \
	"$root/experiments/kfifo-memcpy-lowering/memmove_overlap_runner.c" \
	"$result/loader/ebpfos-elf.c" "$result/loader/ebpfos-sha256.c" \
	-o "$work/root/bin/runner"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$work/root/bin/guest-debug-exit"
cp /bin/busybox "$work/root/bin/busybox"
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/runner
status=$?
sync
/bin/guest-debug-exit "$status"
/bin/busybox poweroff -f
INIT
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc --quiet) \
	| gzip -9 > "$work/initramfs.gz"
cp "$kernel_out/arch/x86/boot/bzImage" "$work/bzImage"
cp "$work/root/opt/memmove/overlap.bpf.o" "$result/overlap.bpf.o"
cp "$work/root/bin/runner" "$result/runner"
sha256sum "$work/bzImage" "$result/original.ll" "$result/expanded.ll" \
	"$result/overlap.bpf.o" "$result/runner" "$result/expand_memcpy.so" \
	> "$result/identity.txt"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$work/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 loglevel=0 panic=-1 kunit.enable=0' \
	-nographic -no-reboot > "$result/console.log" 2>&1
qemu_status=$?
set -e
grep 'MEMMOVE_OVERLAP' "$result/console.log" > "$result/summary.txt" || true
printf 'qemu_status=%s\n' "$qemu_status" >> "$result/summary.txt"
printf 'source_mode=%s\n' "$source_mode" >> "$result/summary.txt"
cat "$result/summary.txt"
test "$qemu_status" -eq 1
grep -Eq 'MEMMOVE_OVERLAP_LOAD_REJECT|MEMMOVE_OVERLAP_EXEC_PASS' \
	"$result/console.log"
