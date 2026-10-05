#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
clang_build=${1:?Clang Kbuild output required}
kernel_out=${2:?kernel output directory required}
result=$(realpath -m "${3:?result directory required}")
size_mode=${4:-dynamic}
source_method_result=${5:-}
case "$size_mode" in
	dynamic|fixed16|dispatch|dispatch32|dispatch64|dispatch128|dispatch256|dispatch256map|dispatch32mapmove|dispatch64mapmove|dispatch128mapmove|dispatch256mapmove|dispatch128mapshared|dispatch128maploop|persistent16|persistent16full|persistent16fulldec|persistent16unit|persistent16split|persistent16reload|persistent16migrate|persistent16migratev2|persistent16migratelayout|persistent16migratequeue|persistent16migrateauto|persistent16migraterename|persistent16migratesemantic) ;;
	*) printf 'unsupported size mode: %s\n' "$size_mode" >&2; exit 2 ;;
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
copy_pass=expand-dynamic-memcpy
if [ "$size_mode" = persistent16fulldec ]; then
	copy_pass=expand-dynamic-memcpy-decrement
fi
if [ -n "$source_method_result" ]; then
	source_method_result=$(realpath "$source_method_result")
	mkdir -p "$result/memcpy" "$result/bsr"
	cp -a "$source_method_result/memcpy/." "$result/memcpy/"
	cp -a "$source_method_result/bsr/." "$result/bsr/"
	cp "$source_method_result/memcpy-summary.txt" "$result/memcpy-summary.txt"
	cp "$source_method_result/bsr-summary.txt" "$result/bsr-summary.txt"
	printf 'source_method_result=%s\n' "$source_method_result" \
		> "$result/source-methods.txt"
else
	sh "$root/experiments/kfifo-memcpy-lowering/run.sh" "$clang_build" \
		"$result/memcpy" "$copy_pass" > "$result/memcpy-summary.txt"
	sh "$root/experiments/kfifo-bsr-lowering/run.sh" "$clang_build" \
		"$result/bsr" > "$result/bsr-summary.txt"
fi
if [ "$size_mode" = fixed16 ]; then
	size_flag=-DFIXED_SIZE=16
else
	size_flag=
fi
max_flag=
map_flag=
shared_flag=
loop_flag=
batch_flag=
split_flag=
migrate_flag=
version_flag=
layout_flag=
queue_flag=
auto_flag=
rename_flag=
semantic_flag=
if [ "$size_mode" = persistent16full ] || [ "$size_mode" = persistent16fulldec ]; then
	batch_flag=-DEXACT_BATCH
elif [ "$size_mode" = persistent16unit ] || [ "$size_mode" = persistent16split ] || \
	[ "$size_mode" = persistent16reload ] || [ "$size_mode" = persistent16migrate ] || \
	[ "$size_mode" = persistent16migratev2 ] || \
	[ "$size_mode" = persistent16migratelayout ] || \
	[ "$size_mode" = persistent16migratequeue ] || \
	[ "$size_mode" = persistent16migrateauto ] || \
	[ "$size_mode" = persistent16migraterename ] || \
	[ "$size_mode" = persistent16migratesemantic ]; then
	batch_flag=-DUNIT_REQUEST
fi
if [ "$size_mode" = persistent16migrate ] || [ "$size_mode" = persistent16migratev2 ] || \
	[ "$size_mode" = persistent16migratelayout ] || \
	[ "$size_mode" = persistent16migrateauto ] || \
	[ "$size_mode" = persistent16migraterename ] || \
	[ "$size_mode" = persistent16migratesemantic ]; then
	migrate_flag=-DMIGRATE_MAP
fi
if [ "$size_mode" = persistent16migratev2 ] || \
	[ "$size_mode" = persistent16migratelayout ] || \
	[ "$size_mode" = persistent16migrateauto ] || \
	[ "$size_mode" = persistent16migraterename ] || \
	[ "$size_mode" = persistent16migratesemantic ]; then
	version_flag=-DVERSION_TWO_REPLACEMENT
fi
if [ "$size_mode" = persistent16migratelayout ] || \
	[ "$size_mode" = persistent16migrateauto ] || \
	[ "$size_mode" = persistent16migraterename ] || \
	[ "$size_mode" = persistent16migratesemantic ]; then
	layout_flag=-DLAYOUT_REPLACEMENT
fi
if [ "$size_mode" = persistent16migrateauto ] || \
	[ "$size_mode" = persistent16migraterename ] || \
	[ "$size_mode" = persistent16migratesemantic ]; then
	auto_flag=-DAUTO_LAYOUT_MIGRATION
fi
if [ "$size_mode" = persistent16migraterename ]; then
	rename_flag=-DRENAME_REPLACEMENT
fi
if [ "$size_mode" = persistent16migratesemantic ]; then
	semantic_flag=-DEXPECT_SEMANTIC_MISMATCH
fi
if [ "$size_mode" = persistent16migratequeue ]; then
	queue_flag=-DQUEUE_SEQUENCE
fi
if [ "$size_mode" = persistent16split ]; then
	split_flag=-DSPLIT_METHODS
fi
if [ "$size_mode" = dispatch32 ]; then
	max_flag=-DMAX_CAPACITY=32
elif [ "$size_mode" = dispatch64 ]; then
	max_flag=-DMAX_CAPACITY=64
elif [ "$size_mode" = dispatch128 ]; then
	max_flag=-DMAX_CAPACITY=128
elif [ "$size_mode" = dispatch256 ]; then
	max_flag=-DMAX_CAPACITY=256
elif [ "$size_mode" = dispatch32mapmove ]; then
	max_flag=-DMAX_CAPACITY=32
	map_flag=-DMAP_BACKED
elif [ "$size_mode" = dispatch64mapmove ]; then
	max_flag=-DMAX_CAPACITY=64
	map_flag=-DMAP_BACKED
elif [ "$size_mode" = dispatch128mapmove ]; then
	max_flag=-DMAX_CAPACITY=128
	map_flag=-DMAP_BACKED
elif [ "$size_mode" = dispatch128mapshared ]; then
	max_flag=-DMAX_CAPACITY=128
	map_flag=-DMAP_BACKED
	shared_flag=-DSHARED_RUN_CAPACITY
elif [ "$size_mode" = dispatch128maploop ]; then
	max_flag=-DMAX_CAPACITY=128
	map_flag=-DMAP_BACKED
	loop_flag=-DPRESERVE_LOOPS
elif [ "$size_mode" = dispatch256map ] || [ "$size_mode" = dispatch256mapmove ]; then
	max_flag=-DMAX_CAPACITY=256
	map_flag=-DMAP_BACKED
fi
case "$size_mode" in
	dispatch|dispatch32|dispatch64|dispatch128|dispatch256)
	probe_source="$root/experiments/kfifo-lifecycle/dispatch_probe.bpf.c"
	;;
	dispatch256map|dispatch32mapmove|dispatch64mapmove|dispatch128mapmove|dispatch256mapmove|dispatch128mapshared|dispatch128maploop)
		probe_source="$root/experiments/kfifo-lifecycle/dispatch_map_probe.bpf.c"
		;;
	persistent16|persistent16full|persistent16fulldec|persistent16unit|persistent16reload|persistent16migrate|persistent16migratev2|persistent16migratelayout|persistent16migratequeue|persistent16migrateauto|persistent16migraterename|persistent16migratesemantic)
		probe_source="$root/experiments/kfifo-lifecycle/persistent_probe.bpf.c"
		;;
	persistent16split)
		probe_source="$root/experiments/kfifo-lifecycle/persistent_split_probe.bpf.c"
		;;
	*)
	probe_source="$root/experiments/kfifo-lifecycle/lifecycle_probe.bpf.c"
	;;
esac
clang-19 -target bpf -O2 -g -fshort-wchar $size_flag $max_flag $map_flag $shared_flag $loop_flag $batch_flag $queue_flag \
	-fno-delete-null-pointer-checks -fno-builtin-wcslen \
	-S -emit-llvm \
	"$probe_source" \
	-o "$result/wrapper.ll"
llvm-extract-19 --func=__kfifo_init -S \
	"$result/bsr/ctlz.ll" -o "$result/init-method.ll"
llvm-extract-19 --func=__kfifo_in -S \
	"$result/memcpy/__kfifo_in.expanded.ll" -o "$result/in-method.ll"
llvm-extract-19 --func=__kfifo_out -S \
	"$result/memcpy/__kfifo_out.expanded.ll" -o "$result/out-method.ll"
llvm-link-19 -S "$result/wrapper.ll" \
	"$result/init-method.ll" "$result/in-method.ll" "$result/out-method.ll" \
	-o "$result/linked.ll"
case "$size_mode" in
	dispatch|dispatch32|dispatch64|dispatch128|dispatch256|dispatch256map|dispatch32mapmove|dispatch64mapmove|dispatch128mapmove|dispatch256mapmove|dispatch128mapshared|dispatch128maploop|persistent16|persistent16full|persistent16fulldec|persistent16unit|persistent16split|persistent16reload|persistent16migrate|persistent16migratev2|persistent16migratelayout|persistent16migratequeue|persistent16migrateauto|persistent16migraterename|persistent16migratesemantic)
	opt-19 -inline-threshold=10000 \
		-inline-cold-callsite-threshold=10000 \
		-passes='default<O2>' -S "$result/linked.ll" \
		-o "$result/inlined.ll"
	;;
	*)
	opt-19 -inline-threshold=10000 -passes='default<O2>' -S \
		"$result/linked.ll" -o "$result/inlined.ll"
	;;
esac
opt-19 -load-pass-plugin="$result/memcpy/expand_memcpy.so" \
	-passes="$copy_pass" -S "$result/inlined.ll" \
	-o "$result/final.ll"
if { [ "$map_flag" = -DMAP_BACKED ] && [ "$size_mode" != dispatch256map ]; } || \
	[ "$size_mode" = persistent16 ] || [ "$size_mode" = persistent16full ] || \
	[ "$size_mode" = persistent16fulldec ] || [ "$size_mode" = persistent16unit ] || \
	[ "$size_mode" = persistent16split ] || [ "$size_mode" = persistent16reload ] || \
	[ "$size_mode" = persistent16migrate ] || [ "$size_mode" = persistent16migratev2 ] || \
	[ "$size_mode" = persistent16migratelayout ] || \
	[ "$size_mode" = persistent16migratequeue ] || \
	[ "$size_mode" = persistent16migrateauto ] || \
	[ "$size_mode" = persistent16migraterename ] || \
	[ "$size_mode" = persistent16migratesemantic ]; then
	mv "$result/final.ll" "$result/pre-memmove.ll"
	opt-19 -load-pass-plugin="$result/memcpy/expand_memcpy.so" \
		-passes=expand-dynamic-memmove -S "$result/pre-memmove.ll" \
		-o "$result/final.ll"
	if grep -q 'call void @llvm.memmove' "$result/final.ll"; then
		printf 'dynamic memmove remained after lowering\n' >&2
		exit 1
	fi
fi
if grep -q 'call.*@__kfifo_init|call.*@__kfifo_in|call.*@__kfifo_out|call void @llvm.memcpy' \
	"$result/final.ll"; then
	printf 'source calls or dynamic memcpy remained after lowering\n' >&2
	exit 1
fi
if [ "$size_mode" = dynamic ]; then
	grep -q 'ctlz' "$result/final.ll"
fi
set +e
llc-19 -march=bpf -filetype=obj "$result/final.ll" \
	-o "$result/inlined.raw.o" > "$result/codegen.log" 2>&1
codegen_status=$?
set -e
if [ "$codegen_status" -ne 0 ]; then
	printf 'codegen_status=%s\nsize_mode=%s\nkvm_executed=no\n' \
		"$codegen_status" "$size_mode" > "$result/summary.txt"
	sha256sum "$result/final.ll" "$result/codegen.log" \
		> "$result/identity.txt"
	cat "$result/summary.txt"
	if [ "$size_mode" = dispatch256 ] && \
		grep -q 'BPF stack limit is exceeded' "$result/codegen.log"; then
		exit 0
	fi
	if [ "$size_mode" = dispatch256map ] && \
		grep -q "built-in function 'memmove' is not supported" "$result/codegen.log"; then
		exit 0
	fi
	cat "$result/codegen.log" >&2
	exit 1
fi
raw="$result/inlined.raw.o"
llvm-objcopy-19 --remove-section=.export_symbol \
	--remove-section=.rel.export_symbol \
	"$raw" "$work/root/opt/kfifo/lifecycle.bpf.o"
if [ "$size_mode" = persistent16migratev2 ] || \
	[ "$size_mode" = persistent16migratelayout ] || \
	[ "$size_mode" = persistent16migratequeue ] || \
	[ "$size_mode" = persistent16migrateauto ] || \
	[ "$size_mode" = persistent16migraterename ] || \
	[ "$size_mode" = persistent16migratesemantic ]; then
	v2_layout_flag=
	if [ "$size_mode" = persistent16migraterename ]; then
		v2_layout_flag=-DVERSION_THREE_LAYOUT
	elif [ "$size_mode" = persistent16migratelayout ] || \
		[ "$size_mode" = persistent16migrateauto ] || \
		[ "$size_mode" = persistent16migratesemantic ]; then
		v2_layout_flag=-DVERSION_TWO_LAYOUT
	fi
	v2_semantic_flag=
	if [ "$size_mode" = persistent16migratesemantic ]; then
		v2_semantic_flag=-DVERSION_BAD_SEMANTICS
	fi
	clang-19 -target bpf -O2 -g -fshort-wchar $batch_flag $queue_flag $v2_layout_flag $v2_semantic_flag -DVERSION_TWO \
		-fno-delete-null-pointer-checks -fno-builtin-wcslen \
		-S -emit-llvm "$probe_source" -o "$result/wrapper-v2.ll"
	llvm-link-19 -S "$result/wrapper-v2.ll" \
		"$result/init-method.ll" "$result/in-method.ll" \
		"$result/out-method.ll" -o "$result/linked-v2.ll"
	opt-19 -inline-threshold=10000 -inline-cold-callsite-threshold=10000 \
		-passes='default<O2>' -S "$result/linked-v2.ll" \
		-o "$result/inlined-v2.ll"
	opt-19 -load-pass-plugin="$result/memcpy/expand_memcpy.so" \
		-passes="$copy_pass" -S "$result/inlined-v2.ll" \
		-o "$result/pre-memmove-v2.ll"
	opt-19 -load-pass-plugin="$result/memcpy/expand_memcpy.so" \
		-passes=expand-dynamic-memmove -S "$result/pre-memmove-v2.ll" \
		-o "$result/final-v2.ll"
	if grep -q 'call.*@__kfifo_init|call.*@__kfifo_in|call.*@__kfifo_out|call void @llvm.memcpy|call void @llvm.memmove' \
		"$result/final-v2.ll"; then
		printf 'source or copy calls remained in v2\n' >&2
		exit 1
	fi
	llc-19 -march=bpf -filetype=obj "$result/final-v2.ll" \
		-o "$result/inlined-v2.raw.o" > "$result/codegen-v2.log" 2>&1
	llvm-objcopy-19 --remove-section=.export_symbol \
		--remove-section=.rel.export_symbol \
		"$result/inlined-v2.raw.o" \
		"$work/root/opt/kfifo/lifecycle_v2.bpf.o"
	cp "$work/root/opt/kfifo/lifecycle_v2.bpf.o" "$result/lifecycle_v2.bpf.o"
fi
if [ "$size_mode" = persistent16migrateauto ] || \
	[ "$size_mode" = persistent16migraterename ] || \
	[ "$size_mode" = persistent16migratesemantic ]; then
	rename_args=
	if [ "$size_mode" = persistent16migraterename ]; then
		rename_args='--rename in=produced --rename out=consumed'
	fi
	python3 "$root/experiments/kfifo-lifecycle/generate-layout-migration.py" \
		"$work/root/opt/kfifo/lifecycle.bpf.o" \
		"$result/lifecycle_v2.bpf.o" "$result" \
		--init-u32 generation=2 $rename_args > "$result/migration-generator.txt"
fi
runner_source="$root/experiments/kfifo-lifecycle/lifecycle_runner.c"
if [ "$size_mode" = persistent16 ] || [ "$size_mode" = persistent16full ] || \
	[ "$size_mode" = persistent16fulldec ] || [ "$size_mode" = persistent16unit ] || \
	[ "$size_mode" = persistent16split ]; then
	runner_source="$root/experiments/kfifo-lifecycle/persistent_runner.c"
elif [ "$size_mode" = persistent16reload ] || [ "$size_mode" = persistent16migrate ] || \
	[ "$size_mode" = persistent16migratev2 ] || \
	[ "$size_mode" = persistent16migratelayout ] || \
	[ "$size_mode" = persistent16migrateauto ] || \
	[ "$size_mode" = persistent16migraterename ] || \
	[ "$size_mode" = persistent16migratesemantic ]; then
	runner_source="$root/experiments/kfifo-lifecycle/persistent_reload_runner.c"
elif [ "$size_mode" = persistent16migratequeue ]; then
	runner_source="$root/experiments/kfifo-lifecycle/persistent_queue_runner.c"
fi
cc -std=gnu11 -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	$size_flag $max_flag $map_flag $batch_flag $split_flag $migrate_flag $version_flag $layout_flag $auto_flag $rename_flag $semantic_flag \
	-I"$result" -I"$result/loader" -I"$root/kernel/include/uapi" \
	"$runner_source" \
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
cp "$work/root/opt/kfifo/lifecycle.bpf.o" "$result/lifecycle.bpf.o"
cp "$work/root/bin/runner" "$result/runner"
sha256sum "$work/bzImage" "$result/wrapper.ll" \
	"$result/init-method.ll" "$result/in-method.ll" \
	"$result/out-method.ll" "$result/linked.ll" \
	"$result/inlined.ll" "$result/final.ll" "$raw" \
	"$result/lifecycle.bpf.o" "$result/runner" \
	"$result/loader/ebpfos-elf.c" "$result/loader/ebpfos-elf.h" \
	"$result/loader/ebpfos-sha256.c" "$result/loader/ebpfos-sha256.h" \
	> "$result/identity.txt"
if [ "$size_mode" = persistent16migratev2 ] || \
	[ "$size_mode" = persistent16migratelayout ] || \
	[ "$size_mode" = persistent16migratequeue ] || \
	[ "$size_mode" = persistent16migrateauto ] || \
	[ "$size_mode" = persistent16migraterename ] || \
	[ "$size_mode" = persistent16migratesemantic ]; then
	sha256sum "$result/wrapper-v2.ll" "$result/linked-v2.ll" \
		"$result/inlined-v2.ll" "$result/final-v2.ll" \
		"$result/lifecycle_v2.bpf.o" >> "$result/identity.txt"
fi
if [ "$size_mode" = persistent16migrateauto ] || \
	[ "$size_mode" = persistent16migraterename ] || \
	[ "$size_mode" = persistent16migratesemantic ]; then
	sha256sum "$result/migration-plan.json" "$result/migration_plan.h" \
		>> "$result/identity.txt"
fi
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$work/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 loglevel=0 panic=-1 kunit.enable=0' \
	-nographic -no-reboot > "$result/console.log" 2>&1
qemu_status=$?
set -e
grep -E 'KFIFO_LIFECYCLE|KFIFO_PERSISTENT|KFIFO_RELOAD|KFIFO_QUEUE' "$result/console.log" > "$result/summary.txt" || true
printf 'qemu_status=%s\n' "$qemu_status" >> "$result/summary.txt"
printf 'build_mode=llvm_inline\n' >> "$result/summary.txt"
printf 'size_mode=%s\n' "$size_mode" >> "$result/summary.txt"
printf 'codegen_status=0\n' >> "$result/summary.txt"
cat "$result/summary.txt"
test "$qemu_status" -eq 1
grep -Eq 'KFIFO_LIFECYCLE_LOAD_REJECT|KFIFO_LIFECYCLE_EXEC_PASS|KFIFO_PERSISTENT_LOAD_REJECT|KFIFO_PERSISTENT_EXEC_PASS|KFIFO_RELOAD_FIRST_LOAD_REJECT|KFIFO_RELOAD_SECOND_LOAD_REJECT|KFIFO_RELOAD_EXEC_PASS|KFIFO_RELOAD_MIGRATE_EXEC_PASS|KFIFO_RELOAD_V2_EXEC_PASS|KFIFO_RELOAD_LAYOUT_EXEC_PASS|KFIFO_RELOAD_AUTO_EXEC_PASS|KFIFO_RELOAD_RENAME_EXEC_PASS|KFIFO_RELOAD_SEMANTIC_COLLISION_DETECTED|KFIFO_QUEUE_FIRST_LOAD_REJECT|KFIFO_QUEUE_SECOND_LOAD_REJECT|KFIFO_QUEUE_MIGRATE_EXEC_PASS' \
	"$result/console.log"
