#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output directory required}
result=${2:?result directory required}
mode=${3:-offset}
case "$mode" in
	offset) free_define=; expected_define= ;;
	casted) free_define=-DFREE_CASTED; expected_define=-DEXPECT_CASTED_FREE ;;
	*) echo "unknown mode: $mode" >&2; exit 2 ;;
esac
mkdir -p "$result"
work=$(mktemp -d "$result/work.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/fault" "$work/kernel"
cp "$kernel_out/arch/x86/boot/bzImage" "$work/kernel/bzImage"
file "$work/kernel/bzImage" > "$result/kernel.txt"
clang --version | head -1 > "$result/compiler.txt"
"$root/kernel/scripts/extract-vmlinux" "$work/kernel/bzImage" \
	> "$work/kernel/vmlinux" 2> "$result/extract-vmlinux.log"
bpftool="$root/kernel/tools/bpf/bpftool/bpftool"
alloc_id=$($bpftool btf dump file "$work/kernel/vmlinux" format raw |
	awk '$2=="FUNC" && $3=="\047bpf_arena_alloc_pages\047" {
		gsub(/[][]/, "", $1); print $1; exit
	}')
test -n "$alloc_id"
printf 'bpf_arena_alloc_pages_btf_id=%s\n' "$alloc_id" > "$result/build.txt"
free_id=$($bpftool btf dump file "$work/kernel/vmlinux" format raw |
	awk '$2=="FUNC" && $3=="\047bpf_arena_free_pages\047" {
		gsub(/[][]/, "", $1); print $1; exit
	}')
test -n "$free_id"
printf 'bpf_arena_free_pages_btf_id=%s\n' "$free_id" >> "$result/build.txt"
printf 'free_pointer_mode=%s\n' "$mode" >> "$result/build.txt"
clang -target bpf -O2 -g -D__TARGET_ARCH_x86 -Wall -Wextra -Werror \
	$free_define \
	-c "$root/experiments/arena-fault-semantics/provider.bpf.c" \
	-o "$work/root/opt/fault/provider.bpf.o"
cc -std=gnu11 -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	$expected_define \
	-DARENA_ALLOC_BTF_ID="$alloc_id" -DARENA_FREE_BTF_ID="$free_id" \
	-I"$root/cmd" \
	-I"$root/kernel/include/uapi" \
	"$root/experiments/arena-fault-semantics/runner.c" \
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
cp "$work/root/opt/fault/provider.bpf.o" "$result/provider.bpf.o"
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
grep -E 'ARENA_(FAULT|FREE|RAW_RETURN)_' "$result/console.log" > "$result/summary.txt" || true
printf 'qemu_status=%s\n' "$qemu_status" >> "$result/summary.txt"
cat "$result/summary.txt"
test "$qemu_status" -eq 1
if test "$mode" = offset; then
	grep -q '^ARENA_FAULT_SEMANTICS_PASS' "$result/console.log"
	grep -q '^ARENA_RAW_RETURN_RESULT value=0' "$result/console.log"
else
	grep -q '^ARENA_CASTED_FREE_OBSERVED' "$result/console.log"
fi
grep -q '^ARENA_FREE_RESULT ' "$result/console.log"
