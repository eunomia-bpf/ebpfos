#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
clang_build=${1:?Clang Kbuild output required}
kernel_out=${2:?kernel output directory required}
result=$(realpath -m "${3:?result directory required}")
copy_pass=${4:-expand-dynamic-memcpy}
mkdir -p "$result"
work=$(mktemp -d "$result/work.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM
mkdir -p "$work/root/bin" "$work/root/dev"
sh "$root/experiments/kfifo-memcpy-lowering/run.sh" "$clang_build" \
	"$result/compiler" "$copy_pass" > "$result/compiler-summary.txt"

for method in __kfifo_in __kfifo_out; do
	for variant in original expanded; do
		if [ "$variant" = original ]; then
			input="$result/compiler/compiler/$method/lowered.ll"
		else
			input="$result/compiler/$method.expanded.ll"
		fi
		llc-19 -march=x86-64 -filetype=obj "$input" \
			-o "$work/$method.$variant.raw.o"
		llvm-objcopy-19 --remove-section=.export_symbol \
			--remove-section=.rela.export_symbol \
			"$work/$method.$variant.raw.o" \
			"$work/$method.$variant.no-export.o"
		llvm-objcopy-19 --strip-unneeded \
			"$work/$method.$variant.no-export.o" \
			"$work/$method.$variant.o"
		if [ "$variant" = expanded ]; then
			llvm-objcopy-19 \
				--redefine-sym="$method=${method}_expanded" \
				"$work/$method.$variant.o"
		fi
		cp "$work/$method.$variant.o" "$result/$method.$variant.native.o"
	done
done
cc -std=gnu11 -O2 -static -Wall -Wextra -Werror \
	"$root/experiments/kfifo-memcpy-lowering/native_differential.c" \
	"$work/__kfifo_in.original.o" "$work/__kfifo_in.expanded.o" \
	"$work/__kfifo_out.original.o" "$work/__kfifo_out.expanded.o" \
	-o "$work/root/bin/native-differential"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$work/root/bin/guest-debug-exit"
cp /bin/busybox "$work/root/bin/busybox"
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/native-differential
status=$?
sync
/bin/guest-debug-exit "$status"
/bin/busybox poweroff -f
INIT
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc --quiet) \
	| gzip -9 > "$work/initramfs.gz"
cp "$kernel_out/arch/x86/boot/bzImage" "$work/bzImage"
cp "$work/root/bin/native-differential" "$result/native-differential"
sha256sum "$work/bzImage" "$result/native-differential" \
	"$result"/*.native.o > "$result/identity.txt"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$work/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 loglevel=0 panic=-1 kunit.enable=0' \
	-nographic -no-reboot > "$result/console.log" 2>&1
qemu_status=$?
set -e
grep 'KFIFO_MEMCPY' "$result/console.log" > "$result/summary.txt" || true
printf 'qemu_status=%s\n' "$qemu_status" >> "$result/summary.txt"
printf 'copy_pass=%s\n' "$copy_pass" >> "$result/summary.txt"
cat "$result/summary.txt"
test "$qemu_status" -eq 1
grep -q 'KFIFO_MEMCPY_NATIVE_DIFF_PASS cases=512 methods=2 seed=0x6d656d63' \
	"$result/console.log"
