#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output directory required}
result=${2:?result directory required}
compiler=${3:-clang-19}
mode=${4:-dynamic}
case "$mode" in
	dynamic) extra_define= ;;
	constant) extra_define=-DZERO_CONST ;;
	stress) extra_define= ;;
	*) echo "unknown mode: $mode" >&2; exit 2 ;;
esac
mkdir -p "$result"
work=$(mktemp -d "$result/work.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/atomic" "$work/kernel"
cp "$kernel_out/vmlinux" "$work/kernel/vmlinux"
cp "$kernel_out/arch/x86/boot/bzImage" "$work/kernel/bzImage"
"$compiler" --version | head -1 > "$result/compiler.txt"

# This probe is diagnostic: a compiler failure is recorded as a result.
set +e
"$compiler" -target bpf -mcpu=v3 -O2 -g -D__TARGET_ARCH_x86 \
	$extra_define \
	-Wall -Wextra -Werror \
	-c "$root/experiments/arena-atomic-rmw/load_probe.bpf.c" \
	-o "$result/load_probe.bpf.o" > "$result/load_probe.compiler.log" 2>&1
load_status=$?
set -e
printf 'atomic_load_compile_status=%s\n' "$load_status" > "$result/build.txt"
printf 'zero_read_mode=%s\n' "$mode" >> "$result/build.txt"

bpftool="$root/kernel/tools/bpf/bpftool/bpftool"
alloc_id=$($bpftool btf dump file "$work/kernel/vmlinux" format raw |
	awk '$2=="FUNC" && $3=="\047bpf_arena_alloc_pages\047" {
		gsub(/[][]/, "", $1); print $1; exit
	}')
test -n "$alloc_id"
printf 'bpf_arena_alloc_pages_btf_id=%s\n' "$alloc_id" >> "$result/build.txt"
"$compiler" -target bpf -mcpu=v3 -O2 -g -D__TARGET_ARCH_x86 \
	$extra_define \
	-Wall -Wextra -Werror \
	-c "$root/experiments/arena-atomic-rmw/provider.bpf.c" \
	-o "$work/root/opt/atomic/provider.bpf.o" \
	> "$result/provider.compiler.log" 2>&1
if test "$mode" = stress; then
	stress_define=-DCONCURRENT_STRESS
else
	stress_define=
fi
cc -std=gnu11 -O2 -static -pthread -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	$stress_define \
	-DARENA_ALLOC_BTF_ID="$alloc_id" -I"$root/cmd" \
	-I"$root/kernel/include/uapi" \
	"$root/experiments/arena-atomic-rmw/runner.c" \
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
cp "$work/root/opt/atomic/provider.bpf.o" "$result/provider.bpf.o"
cp "$work/root/bin/runner" "$result/runner"
sha256sum "$work/kernel/bzImage" "$work/kernel/vmlinux" \
	"$result/provider.bpf.o" "$result/runner" > "$result/identity.txt"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$work/kernel/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 loglevel=0 panic=-1 kunit.enable=0' -nographic -no-reboot \
	> "$result/console.log" 2>&1
qemu_status=$?
set -e
grep 'ATOMIC_' "$result/console.log" > "$result/summary.txt" || true
printf 'qemu_status=%s\n' "$qemu_status" >> "$result/summary.txt"
cat "$result/summary.txt"
if test "$mode" = constant; then
	test "$qemu_status" -eq 3
	grep -q 'BPF_ATOMIC stores into R2 arena is not allowed' \
		"$result/console.log"
else
	test "$qemu_status" -eq 1
	grep -q '^ATOMIC_RMW_PASS' "$result/console.log"
	if test "$mode" = stress; then
		grep -q '^ATOMIC_CONCURRENCY_PASS' "$result/console.log"
	fi
fi
