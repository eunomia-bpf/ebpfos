#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=$(realpath "${1:?kernel output required}")
source_result=$(realpath "${2:?source BPF result required}")
result=$(realpath -m "${3:?result directory required}")
mapping_mode=${4:-correct}
replacement_result=$(realpath "${5:-$source_result}")
case "$mapping_mode" in
	correct) rename_flags=; runner_flag= ;;
	swap)
		rename_flags='--rename produced=consumed --rename consumed=produced'
		runner_flag=-DNEGATIVE_MIGRATION
		;;
	layout)
		rename_flags='--init-u32 epoch=2'
		runner_flag=-DLAYOUT_REPLACEMENT
		;;
	layout_swap)
		rename_flags='--init-u32 epoch=2 --rename produced=consumed --rename consumed=produced'
		runner_flag='-DLAYOUT_REPLACEMENT -DNEGATIVE_MIGRATION'
		;;
	*) printf 'unsupported mapping mode: %s\n' "$mapping_mode" >&2; exit 2 ;;
esac
mkdir -p "$result/loader"
work=$(mktemp -d "$result/work.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/kfifo"

python3 "$root/experiments/kfifo-lifecycle/generate-layout-migration.py" \
	"$source_result/dynamic_lifecycle.bpf.o" \
	"$replacement_result/dynamic_lifecycle.bpf.o" "$result" $rename_flags \
	> "$result/migration-generator.log"
loader_commit=59f89c7
for file in ebpfos-elf.c ebpfos-elf.h ebpfos-sha256.c ebpfos-sha256.h; do
	git -C "$root" show "$loader_commit:cmd/$file" > "$result/loader/$file"
done
printf 'loader_commit=%s\nsource_result=%s\nreplacement_result=%s\nmapping_mode=%s\n' \
	"$loader_commit" "$source_result" "$replacement_result" \
	"$mapping_mode" > "$result/sources.txt"
cc -std=gnu11 -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	$runner_flag \
	-I"$result" -I"$result/loader" -I"$root/kernel/include/uapi" \
	"$root/experiments/kfifo-ir-capacity/dynamic_migrate_runner.c" \
	"$result/loader/ebpfos-elf.c" "$result/loader/ebpfos-sha256.c" \
	-o "$work/root/bin/runner"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$work/root/bin/guest-debug-exit"
cp /bin/busybox "$work/root/bin/busybox"
cp "$source_result/dynamic_lifecycle.bpf.o" \
	"$work/root/opt/kfifo/dynamic_lifecycle.bpf.o"
cp "$replacement_result/dynamic_lifecycle.bpf.o" \
	"$work/root/opt/kfifo/replacement.bpf.o"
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
cp "$work/root/bin/runner" "$result/runner"
sha256sum "$work/bzImage" "$source_result/dynamic_lifecycle.bpf.o" \
	"$replacement_result/dynamic_lifecycle.bpf.o" \
	"$result/migration-plan.json" "$result/migration_plan.h" \
	"$result/runner" > "$result/identity.txt"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$work/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 loglevel=0 panic=-1 kunit.enable=0' \
	-nographic -no-reboot > "$result/console.log" 2>&1
qemu_status=$?
set -e
grep 'KFIFO_DYNAMIC_MIGRATE' "$result/console.log" \
	> "$result/summary.txt" || true
printf 'qemu_status=%s\nmapping_mode=%s\n' "$qemu_status" \
	"$mapping_mode" >> "$result/summary.txt"
cat "$result/summary.txt"
if [ "$mapping_mode" = correct ]; then
	test "$qemu_status" -eq 1
	grep -q 'KFIFO_DYNAMIC_MIGRATE_EXEC_PASS loads=3 migrations=2 calls=68 map_checks=38 sizes=2' \
		"$result/console.log"
elif [ "$mapping_mode" = layout ]; then
	test "$qemu_status" -eq 1
	grep -q 'KFIFO_DYNAMIC_MIGRATE_EXEC_PASS loads=2 migrations=1 calls=44 map_checks=24 sizes=1' \
		"$result/console.log"
elif [ "$mapping_mode" = layout_swap ]; then
	test "$qemu_status" -eq 3
	grep -q 'KFIFO_DYNAMIC_MIGRATE_RETURN_MISMATCH size=32 op=2' \
		"$result/console.log"
else
	test "$qemu_status" -eq 3
	grep -q 'KFIFO_DYNAMIC_MIGRATE_RETURN_MISMATCH size=16 op=2' \
		"$result/console.log"
fi
