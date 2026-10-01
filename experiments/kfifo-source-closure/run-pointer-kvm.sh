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
raw="$result/compiler/__kfifo_skip_r/provider.o"
test -s "$raw"
llvm-objcopy-18 --remove-section=.export_symbol \
	--remove-section=.rel.export_symbol "$raw" "$work/pointer-no-export.o"
llvm-objcopy-18 --strip-unneeded "$work/pointer-no-export.o" \
	"$work/pointer-method.o"
cp "$work/pointer-method.o" "$result/source-method.bpf.o"
llvm-objcopy-18 --dump-section .text="$result/raw-text.bin" "$raw"
llvm-objcopy-18 --dump-section .text="$result/linked-text.bin" \
	"$work/pointer-method.o"
cmp "$result/raw-text.bin" "$result/linked-text.bin"
set +e
clang-18 -target bpf -O2 -g -Wall -Wextra -Werror \
	-c "$root/experiments/kfifo-source-closure/pointer_probe.bpf.c" \
	-o "$result/pointer-clang18.bpf.o" \
	> "$result/clang18-compiler.log" 2>&1
clang18_status=$?
set -e
printf 'clang18_wrapper_status=%s\n' "$clang18_status" > "$result/build.txt"
clang-18 --version | head -1 >> "$result/build.txt"
clang-19 --version | head -1 >> "$result/build.txt"
clang-19 -target bpf -O2 -g -Wall -Wextra -Werror \
	-c "$root/experiments/kfifo-source-closure/pointer_probe.bpf.c" \
	-o "$work/pointer-probe.o"
"$root/kernel/tools/bpf/bpftool/bpftool" gen object \
	"$work/root/opt/kfifo/pointer.bpf.o" \
	"$work/pointer-probe.o" "$work/pointer-method.o"

cp "$kernel_out/arch/x86/boot/bzImage" "$work/kernel/bzImage"
"$root/kernel/scripts/extract-vmlinux" "$work/kernel/bzImage" \
	> "$work/kernel/vmlinux" 2> "$result/extract-vmlinux.log"
bpftool="$root/kernel/tools/bpf/bpftool/bpftool"
alloc_id=$($bpftool btf dump file "$work/kernel/vmlinux" format raw |
	awk '$2=="FUNC" && $3=="\047bpf_arena_alloc_pages\047" {
		gsub(/[][]/, "", $1); print $1; exit
	}')
test -n "$alloc_id"
printf 'bpf_arena_alloc_pages_btf_id=%s\n' "$alloc_id" >> "$result/build.txt"

cc -std=gnu11 -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-DARENA_ALLOC_BTF_ID="$alloc_id" \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$root/experiments/kfifo-source-closure/pointer_runner.c" \
	"$root/cmd/ebpfos-elf.c" "$root/cmd/ebpfos-sha256.c" \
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
file "$work/kernel/bzImage" > "$result/kernel.txt"
cp "$work/root/opt/kfifo/pointer.bpf.o" "$result/pointer.bpf.o"
cp "$work/root/bin/runner" "$result/runner"
sha256sum "$work/kernel/bzImage" "$raw" "$result/source-method.bpf.o" \
	"$result/raw-text.bin" "$result/linked-text.bin" \
	"$result/pointer.bpf.o" "$result/runner" > "$result/identity.txt"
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
grep -Eq '^KFIFO_POINTER_LOAD_REJECT|^KFIFO_POINTER_EXEC_PASS' \
	"$result/console.log"
if grep -q '^KFIFO_POINTER_LOAD_REJECT' "$result/console.log"; then
	grep -q "invalid mem access 'scalar'" "$result/console.log"
fi
