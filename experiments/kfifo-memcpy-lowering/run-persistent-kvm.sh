#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
clang_build=${1:?Clang Kbuild output required}
kernel_out=${2:?kernel output directory required}
result=$(realpath -m "${3:?result directory required}")
opt_level=${4:-O2}
copy_pass=${5:-expand-dynamic-memcpy}
case "$opt_level" in
	O2|O3) ;;
	*) printf 'unsupported LLVM optimization level: %s\n' "$opt_level" >&2; exit 2 ;;
esac
mkdir -p "$result"
work=$(mktemp -d "$result/work.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/kfifo"
# The shared checkout's loader can change during this independent probe.
loader_commit=59f89c7
mkdir -p "$result/loader"
for file in ebpfos-elf.c ebpfos-elf.h ebpfos-sha256.c ebpfos-sha256.h; do
	git -C "$root" show "$loader_commit:cmd/$file" > "$result/loader/$file"
done
printf 'loader_commit=%s\n' "$loader_commit" > "$result/loader-source.txt"
sh "$root/experiments/kfifo-memcpy-lowering/run.sh" "$clang_build" \
	"$result/compiler" "$copy_pass" > "$result/compiler-summary.txt"
clang-19 -target bpf -O2 -g -fshort-wchar \
	-fno-delete-null-pointer-checks -fno-builtin-wcslen \
	-S -emit-llvm \
	"$root/experiments/kfifo-memcpy-lowering/persistent_probe.bpf.c" \
	-o "$result/wrapper.ll"
llvm-extract-19 --func=__kfifo_in -S \
	"$result/compiler/__kfifo_in.expanded.ll" -o "$result/in-method.ll"
llvm-extract-19 --func=__kfifo_out -S \
	"$result/compiler/__kfifo_out.expanded.ll" -o "$result/out-method.ll"
llvm-link-19 -S "$result/wrapper.ll" \
	"$result/in-method.ll" "$result/out-method.ll" \
	-o "$result/linked.ll"
opt-19 -inline-threshold=10000 -passes="default<$opt_level>" -S \
	"$result/linked.ll" -o "$result/inlined.ll"
opt-19 -load-pass-plugin="$result/compiler/expand_memcpy.so" \
	-passes="$copy_pass" -S "$result/inlined.ll" \
	-o "$result/final.ll"
if grep -q 'call.*@__kfifo_in|call.*@__kfifo_out|call void @llvm.memcpy' \
	"$result/final.ll"; then
	printf 'source calls or dynamic memcpy remained after lowering\n' >&2
	exit 1
fi
llc-19 -march=bpf -filetype=obj "$result/final.ll" \
	-o "$result/inlined.raw.o"
raw="$result/inlined.raw.o"
llvm-objcopy-19 --remove-section=.export_symbol \
	--remove-section=.rel.export_symbol \
	"$raw" "$work/root/opt/kfifo/persistent.bpf.o"
cc -std=gnu11 -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$result/loader" -I"$root/kernel/include/uapi" \
	"$root/experiments/kfifo-memcpy-lowering/persistent_runner.c" \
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
cp "$work/root/opt/kfifo/persistent.bpf.o" "$result/persistent.bpf.o"
cp "$work/root/bin/runner" "$result/runner"
sha256sum "$work/bzImage" "$result/wrapper.ll" \
	"$result/in-method.ll" "$result/out-method.ll" "$result/linked.ll" \
	"$result/inlined.ll" "$result/final.ll" "$raw" \
	"$result/persistent.bpf.o" "$result/runner" \
	"$result/loader/ebpfos-elf.c" "$result/loader/ebpfos-elf.h" \
	"$result/loader/ebpfos-sha256.c" "$result/loader/ebpfos-sha256.h" \
	> "$result/identity.txt"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$work/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 loglevel=0 panic=-1 kunit.enable=0' \
	-nographic -no-reboot > "$result/console.log" 2>&1
qemu_status=$?
set -e
grep 'KFIFO_PERSISTENT' "$result/console.log" > "$result/summary.txt" || true
printf 'qemu_status=%s\n' "$qemu_status" >> "$result/summary.txt"
printf 'build_mode=llvm_inline\n' >> "$result/summary.txt"
printf 'opt_level=%s\n' "$opt_level" >> "$result/summary.txt"
printf 'copy_pass=%s\n' "$copy_pass" >> "$result/summary.txt"
cat "$result/summary.txt"
test "$qemu_status" -eq 1
grep -Eq 'KFIFO_PERSISTENT_LOAD_REJECT|KFIFO_PERSISTENT_EXEC_PASS' \
	"$result/console.log"
