#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output directory required}
result=${2:?result directory required}
mkdir -p "$result"
work=$(mktemp -d "$result/work.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/reserve" "$work/kernel"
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
reserve_id=$($bpftool btf dump file "$work/kernel/vmlinux" format raw |
	awk '$2=="FUNC" && $3=="\047bpf_arena_reserve_pages\047" {
		gsub(/[][]/, "", $1); print $1; exit
	}')
test -n "$reserve_id"
printf 'bpf_arena_reserve_pages_btf_id=%s\n' "$reserve_id" >> "$result/build.txt"
clang -target bpf -O2 -g -D__TARGET_ARCH_x86 -Wall -Wextra -Werror \
	-c "$root/experiments/arena-reserved-page/provider.bpf.c" \
	-o "$work/root/opt/reserve/provider.bpf.o"
cc -std=gnu11 -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-DARENA_ALLOC_BTF_ID="$alloc_id" -DARENA_RESERVE_BTF_ID="$reserve_id" \
	-I"$root/cmd" \
	-I"$root/kernel/include/uapi" \
	"$root/experiments/arena-reserved-page/runner.c" \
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
cp "$work/root/opt/reserve/provider.bpf.o" "$result/provider.bpf.o"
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
grep 'ARENA_RESERVE_' "$result/console.log" > "$result/summary.txt" || true
printf 'qemu_status=%s\n' "$qemu_status" >> "$result/summary.txt"
cat "$result/summary.txt"
test "$qemu_status" -eq 1
grep -q '^ARENA_RESERVE_PASS' "$result/console.log"
