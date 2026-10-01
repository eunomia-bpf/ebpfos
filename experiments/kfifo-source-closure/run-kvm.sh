#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
clang_build=${1:?Clang Kbuild output required}
kernel_out=${2:?kernel output directory required}
result=$(realpath -m "${3:?result directory required}")
mkdir -p "$result"
work=$(mktemp -d "$result/work.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/kfifo" "$work/kernel"

sh "$root/experiments/kfifo-source-closure/run.sh" "$clang_build" \
	"$result/compiler" > "$result/compiler-summary.txt"
raw="$result/compiler/__kfifo_out_linear/provider.o"
test -s "$raw"
llvm-objcopy-18 --remove-section=.export_symbol \
	--remove-section=.rel.export_symbol "$raw" "$work/linear-no-export.o"
llvm-objcopy-18 --strip-unneeded "$work/linear-no-export.o" \
	"$work/linear-method.o"
cp "$work/linear-method.o" "$result/source-method.bpf.o"
llvm-objcopy-18 --dump-section .text="$result/raw-text.bin" "$raw"
llvm-objcopy-18 --dump-section .text="$result/linked-text.bin" \
	"$work/linear-method.o"
cmp "$result/raw-text.bin" "$result/linked-text.bin"
clang-18 -target bpf -O2 -g -Wall -Wextra -Werror \
	-c "$root/experiments/kfifo-source-closure/linear_probe.bpf.c" \
	-o "$work/linear-probe.o"
"$root/kernel/tools/bpf/bpftool/bpftool" gen object \
	"$work/root/opt/kfifo/linear.bpf.o" \
	"$work/linear-probe.o" "$work/linear-method.o"
clang-18 -target bpf -O2 -g -Wall -Wextra -Werror \
	-c "$root/experiments/kfifo-source-closure/differential_probe.bpf.c" \
	-o "$work/differential-probe.o"
"$root/kernel/tools/bpf/bpftool/bpftool" gen object \
	"$work/root/opt/kfifo/differential.bpf.o" \
	"$work/differential-probe.o" "$work/linear-method.o"

llc -march=x86-64 -filetype=obj \
	"$result/compiler/__kfifo_out_linear/lowered.ll" \
	-o "$work/linear-native-raw.o"
llvm-objcopy-18 --remove-section=.export_symbol \
	--remove-section=.rela.export_symbol \
	"$work/linear-native-raw.o" "$work/linear-native-no-export.o"
llvm-objcopy-18 --strip-unneeded "$work/linear-native-no-export.o" \
	"$work/linear-native.o"
cc -std=gnu11 -O2 -static -Wall -Wextra -Werror \
	"$root/experiments/kfifo-source-closure/native_oracle.c" \
	"$work/linear-native.o" -o "$work/root/bin/native-oracle"
cc -std=gnu11 -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$root/experiments/kfifo-source-closure/differential_runner.c" \
	"$root/cmd/ebpfos-elf.c" "$root/cmd/ebpfos-sha256.c" \
	"$work/linear-native.o" -o "$work/root/bin/differential-runner"

cc -std=gnu11 -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$root/experiments/kfifo-source-closure/linear_runner.c" \
	"$root/cmd/ebpfos-elf.c" "$root/cmd/ebpfos-sha256.c" \
	-o "$work/root/bin/runner"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$work/root/bin/guest-debug-exit"
cp /bin/busybox "$work/root/bin/busybox"
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/native-oracle
native_status=$?
/bin/runner
status=$?
/bin/differential-runner
diff_status=$?
if [ "$native_status" -ne 0 ]; then status=1; fi
if [ "$diff_status" -ne 0 ]; then status=1; fi
sync
/bin/guest-debug-exit "$status"
/bin/busybox poweroff -f
INIT
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc --quiet) \
	| gzip -9 > "$work/initramfs.gz"
cp "$kernel_out/arch/x86/boot/bzImage" "$work/kernel/bzImage"
file "$work/kernel/bzImage" > "$result/kernel.txt"
cp "$work/root/opt/kfifo/linear.bpf.o" "$result/linear.bpf.o"
cp "$work/root/opt/kfifo/differential.bpf.o" "$result/differential.bpf.o"
cp "$work/root/bin/runner" "$result/runner"
cp "$work/root/bin/differential-runner" "$result/differential-runner"
cp "$work/linear-native.o" "$result/source-method.native.o"
cp "$work/root/bin/native-oracle" "$result/native-oracle"
sha256sum "$work/kernel/bzImage" "$raw" "$result/source-method.bpf.o" \
	"$result/raw-text.bin" "$result/linked-text.bin" \
	"$result/linear.bpf.o" "$result/runner" \
	"$result/differential.bpf.o" "$result/differential-runner" \
	"$result/source-method.native.o" "$result/native-oracle" \
	> "$result/identity.txt"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$work/kernel/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 loglevel=0 panic=-1 kunit.enable=0' \
	-nographic -no-reboot > "$result/console.log" 2>&1
qemu_status=$?
set -e
grep 'KFIFO_' "$result/console.log" > "$result/summary.txt" || true
printf 'qemu_status=%s\n' "$qemu_status" >> "$result/summary.txt"
cat "$result/summary.txt"
test "$qemu_status" -eq 1
grep -q '^KFIFO_SOURCE_METHOD_PASS' "$result/console.log"
grep -q 'KFIFO_NATIVE_RESULT short=131074 long=262146' \
	"$result/console.log"
grep -q '^KFIFO_DIFF_PASS cases=512 seed=0x6b666966' "$result/console.log"
