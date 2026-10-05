#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output directory required}
result=$(realpath -m "${2:?result directory required}")
source_result=$(realpath "${3:?Clang source-method result required}")
binding_target=${4:-data}
descriptor_source=${5:-bpf}
state_layout=${6:-v1}
scalar_binding_mode=${7:-correct}
instance_mode=${8:-single}
capacity_mode=${9:-unchecked}
case "$binding_target" in
	data|source) ;;
	*) printf 'unsupported binding target: %s\n' "$binding_target" >&2; exit 2 ;;
esac
case "$descriptor_source" in
	bpf|x86) ;;
	*) printf 'unsupported descriptor source: %s\n' "$descriptor_source" >&2; exit 2 ;;
esac
case "$state_layout" in
	v1)
		state_object="$source_result/lifecycle.bpf.o"
		layout_flag=
		runner_layout_flag=
		;;
	v2)
		state_object="$source_result/lifecycle_v2.bpf.o"
		layout_flag=-DVERSION_TWO_LAYOUT
		runner_layout_flag=-DSTATE_LAYOUT_V2
		;;
	v3)
		state_object="$source_result/lifecycle_v2.bpf.o"
		layout_flag=-DVERSION_THREE_LAYOUT
		runner_layout_flag=-DSTATE_LAYOUT_V3
		;;
	v4)
		state_object="$result/layout-v4.bpf.o"
		layout_flag='-DVERSION_THREE_LAYOUT -DSHORT_DATA'
		runner_layout_flag='-DSTATE_LAYOUT_V3 -DSTATE_SHORT_DATA'
		;;
	v5)
		state_object="$result/layout-v5.bpf.o"
		layout_flag='-DVERSION_THREE_LAYOUT -DWIDE_ELEMENT -DQUEUE_SEQUENCE'
		runner_layout_flag='-DSTATE_LAYOUT_V3 -DSTATE_WIDE_ELEMENT'
		;;
	v6)
		state_object="$result/layout-v6.bpf.o"
		layout_flag='-DVERSION_THREE_LAYOUT -DWIDE_ELEMENT -DWIDE_SHORT -DQUEUE_SEQUENCE'
		runner_layout_flag='-DSTATE_LAYOUT_V3 -DSTATE_WIDE_ELEMENT -DSTATE_WIDE_SHORT'
		;;
	*) printf 'unsupported state layout: %s\n' "$state_layout" >&2; exit 2 ;;
esac
scalar_flags=
case "$scalar_binding_mode" in
	correct)
		if [ "$state_layout" = v3 ] || [ "$state_layout" = v4 ] ||
		   [ "$state_layout" = v5 ] || [ "$state_layout" = v6 ]; then
			scalar_flags='--scalar in=produced --scalar out=consumed'
		fi
		;;
	swapped)
		if [ "$state_layout" != v3 ] && [ "$state_layout" != v4 ] &&
		   [ "$state_layout" != v5 ] && [ "$state_layout" != v6 ]; then
			printf 'swapped scalars require v3-v6 layout\n' >&2
			exit 2
		fi
		scalar_flags='--scalar in=consumed --scalar out=produced'
		;;
	*) printf 'unsupported scalar binding mode: %s\n' "$scalar_binding_mode" >&2; exit 2 ;;
esac
case "$instance_mode" in
	single)
		instance_flags=
		;;
	multi)
		instance_flags=-DMULTI_INSTANCE
		;;
	alias)
		instance_flags='-DMULTI_INSTANCE -DMULTI_INSTANCE_ALIAS'
		;;
	*) printf 'unsupported instance mode: %s\n' "$instance_mode" >&2; exit 2 ;;
esac
case "$capacity_mode" in
	unchecked) capacity_flags= ;;
	checked) capacity_flags='--capacity data=16' ;;
	checked32) capacity_flags='--capacity data=32' ;;
	*) printf 'unsupported capacity mode: %s\n' "$capacity_mode" >&2; exit 2 ;;
esac
if { [ "$state_layout" = v4 ] || [ "$state_layout" = v5 ] ||
	[ "$state_layout" = v6 ]; } && [ "$instance_mode" != single ]; then
	printf 'v4-v6 layouts require single instance\n' >&2
	exit 2
fi
mkdir -p "$result"
work=$(mktemp -d "$result/work.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/kfifo" "$result/loader"
if [ "$state_layout" = v4 ] || [ "$state_layout" = v5 ] ||
	[ "$state_layout" = v6 ]; then
	clang-19 -target bpf -O0 -g -fshort-wchar -DUNIT_REQUEST $layout_flag \
		-c "$root/experiments/kfifo-lifecycle/persistent_probe.bpf.c" \
		-o "$state_object" > "$result/layout-codegen.log" 2>&1
fi

printf 'source_method_result=%s\n' "$source_result" > "$result/source-methods.txt"
if [ "$descriptor_source" = x86 ]; then
	llc-19 -filetype=obj \
		"$source_result/memcpy/compiler/sources/lib/kfifo/source.ll" \
		-o "$result/kfifo-source-x86.o" > "$result/x86-codegen.log" 2>&1
	python3 "$root/experiments/kfifo-descriptor-binding/generate.py" \
		"$state_object" "$result" \
		--descriptor-object "$result/kfifo-source-x86.o" \
		--pointer "data=$binding_target" $scalar_flags $capacity_flags > "$result/generator.txt"
else
	python3 "$root/experiments/kfifo-descriptor-binding/generate.py" \
		"$state_object" "$result" \
		--pointer "data=$binding_target" $scalar_flags $capacity_flags > "$result/generator.txt"
fi
loader_commit=59f89c7
for file in ebpfos-elf.c ebpfos-elf.h ebpfos-sha256.c ebpfos-sha256.h; do
	git -C "$root" show "$loader_commit:cmd/$file" > "$result/loader/$file"
done
printf 'loader_commit=%s\n' "$loader_commit" > "$result/loader-source.txt"
clang-19 -target bpf -O2 -g -fshort-wchar -DUNIT_REQUEST $layout_flag \
	$instance_flags \
	-DGENERATED_BINDING -I"$result" \
	-fno-delete-null-pointer-checks -fno-builtin-wcslen \
	-S -emit-llvm \
	"$root/experiments/kfifo-lifecycle/persistent_probe.bpf.c" \
	-o "$result/wrapper.ll"
llvm-extract-19 --func=__kfifo_init -S \
	"$source_result/bsr/ctlz.ll" -o "$result/init-method.ll"
llvm-extract-19 --func=__kfifo_in -S \
	"$source_result/memcpy/__kfifo_in.expanded.ll" -o "$result/in-method.ll"
llvm-extract-19 --func=__kfifo_out -S \
	"$source_result/memcpy/__kfifo_out.expanded.ll" -o "$result/out-method.ll"
llvm-link-19 -S "$result/wrapper.ll" \
	"$result/init-method.ll" "$result/in-method.ll" "$result/out-method.ll" \
	-o "$result/linked.ll"
opt-19 -inline-threshold=10000 -inline-cold-callsite-threshold=10000 \
	-passes='default<O2>' -S "$result/linked.ll" -o "$result/inlined.ll"
opt-19 -load-pass-plugin="$source_result/memcpy/expand_memcpy.so" \
	-passes=expand-dynamic-memcpy -S "$result/inlined.ll" \
	-o "$result/pre-memmove.ll"
opt-19 -load-pass-plugin="$source_result/memcpy/expand_memcpy.so" \
	-passes=expand-dynamic-memmove -S "$result/pre-memmove.ll" \
	-o "$result/final.ll"
if grep -q 'call.*@__kfifo_init|call.*@__kfifo_in|call.*@__kfifo_out|call void @llvm.memcpy|call void @llvm.memmove' \
	"$result/final.ll"; then
	printf 'source or copy calls remained after lowering\n' >&2
	exit 1
fi
llc-19 -march=bpf -filetype=obj "$result/final.ll" \
	-o "$result/lifecycle.raw.o" > "$result/codegen.log" 2>&1
llvm-objcopy-19 --remove-section=.export_symbol \
	--remove-section=.rel.export_symbol \
	"$result/lifecycle.raw.o" "$work/root/opt/kfifo/lifecycle.bpf.o"
cc -std=gnu11 -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-DUNIT_REQUEST $runner_layout_flag \
	$instance_flags \
	-I"$result/loader" -I"$root/kernel/include/uapi" \
	"$root/experiments/kfifo-lifecycle/persistent_runner.c" \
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
python3 "$root/experiments/kfifo-descriptor-binding/generate.py" \
	"$result/lifecycle.bpf.o" "$result/current-layout" \
	--pointer "data=$binding_target" $scalar_flags $capacity_flags > "$result/current-layout-summary.txt"
cmp "$result/binding-plan.json" "$result/current-layout/binding-plan.json"
sha256sum "$work/bzImage" "$result/binding-plan.json" \
	"$result/fifo_binding.h" "$result/wrapper.ll" "$result/final.ll" \
	"$result/lifecycle.bpf.o" "$result/runner" \
	"$source_result/memcpy/expand_memcpy.so" > "$result/identity.txt"
if [ "$descriptor_source" = x86 ]; then
	sha256sum "$result/kfifo-source-x86.o" >> "$result/identity.txt"
fi
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$work/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 loglevel=0 panic=-1 kunit.enable=0' \
	-nographic -no-reboot > "$result/console.log" 2>&1
qemu_status=$?
set -e
grep 'KFIFO_PERSISTENT' "$result/console.log" > "$result/summary.txt" || true
printf 'qemu_status=%s\nbinding_target=%s\ndescriptor_source=%s\nstate_layout=%s\nscalar_binding_mode=%s\ninstance_mode=%s\ncapacity_mode=%s\n' \
	"$qemu_status" "$binding_target" "$descriptor_source" "$state_layout" \
	"$scalar_binding_mode" "$instance_mode" "$capacity_mode" >> "$result/summary.txt"
cat "$result/summary.txt"
if [ "$binding_target" = data ] && [ "$scalar_binding_mode" = correct ] &&
	[ "$instance_mode" != alias ] && [ "$state_layout" != v4 ] &&
	[ "$state_layout" != v6 ]; then
	test "$qemu_status" -eq 1
	if [ "$state_layout" = v5 ]; then
		grep -q 'KFIFO_PERSISTENT_EXEC_PASS methods=3 calls=19 map_checks=13 esize=2' \
			"$result/console.log"
	elif [ "$instance_mode" = multi ]; then
		grep -q 'KFIFO_PERSISTENT_EXEC_PASS methods=3 calls=6 map_checks=10 instances=2' \
			"$result/console.log"
	else
		grep -q 'KFIFO_PERSISTENT_EXEC_PASS methods=3 calls=8 map_checks=6' \
			"$result/console.log"
	fi
else
	test "$qemu_status" -eq 3
	grep -q 'KFIFO_PERSISTENT_STATE_MISMATCH' "$result/console.log"
fi
