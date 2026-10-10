#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
canonical=${1:?canonical directory containing linked-ir.bc required}
kernel_out=${2:?kernel output directory required}
result=$(realpath -m "${3:?result directory required}")
mkdir -p "$result"
work=$(mktemp -d "$result/work.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM
mkdir -p "$work/root/bin" "$work/root/dev"
sh "$root/experiments/kfifo-bsr-lowering/run.sh" "$canonical" \
	"$result/compiler" > "$result/compiler-summary.txt"
for variant in original ctlz; do
	if [ "$variant" = original ]; then
		input="$result/compiler/compiler/__kfifo_init/source.ll"
	else
		input="$result/compiler/ctlz.ll"
	fi
	llc-19 -march=x86-64 -filetype=obj "$input" \
		-o "$work/$variant.raw.o"
	llvm-objcopy-19 --remove-section=.export_symbol \
		--remove-section=.rela.export_symbol \
		"$work/$variant.raw.o" "$work/$variant.no-export.o"
	llvm-objcopy-19 --strip-unneeded "$work/$variant.no-export.o" \
		"$work/$variant.o"
	if [ "$variant" = ctlz ]; then
		llvm-objcopy-19 --redefine-sym=__kfifo_init=__kfifo_init_ctlz \
			"$work/$variant.o"
	fi
	cp "$work/$variant.o" "$result/$variant.native.o"
done
cc -std=gnu11 -O2 -static -Wall -Wextra -Werror \
	"$root/experiments/kfifo-bsr-lowering/native_differential.c" \
	"$work/original.o" "$work/ctlz.o" \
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
	"$result/original.native.o" "$result/ctlz.native.o" \
	> "$result/identity.txt"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$work/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 loglevel=0 panic=-1 kunit.enable=0' \
	-nographic -no-reboot > "$result/console.log" 2>&1
qemu_status=$?
set -e
grep 'KFIFO_BSR' "$result/console.log" > "$result/summary.txt" || true
printf 'qemu_status=%s\n' "$qemu_status" >> "$result/summary.txt"
cat "$result/summary.txt"
test "$qemu_status" -eq 1
grep -q 'KFIFO_BSR_NATIVE_DIFF_PASS cases=512 seed=0x62737231' \
	"$result/console.log"
