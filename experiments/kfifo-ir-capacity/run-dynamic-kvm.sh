#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=$(realpath "${1:?kernel output required}")
source_result=$(realpath "${2:?source-method result required}")
x86_result=$(realpath "${3:?x86 descriptor result required}")
result=$(realpath -m "${4:?result directory required}")
binding_mode=${5:-manual}
case "$binding_mode" in
	manual|generated) ;;
	*) printf 'unsupported binding mode: %s\n' "$binding_mode" >&2; exit 2 ;;
esac
mkdir -p "$result/loader"
work=$(mktemp -d "$result/work.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/kfifo"

loader_commit=59f89c7
for file in ebpfos-elf.c ebpfos-elf.h ebpfos-sha256.c ebpfos-sha256.h; do
	git -C "$root" show "$loader_commit:cmd/$file" > "$result/loader/$file"
done
printf 'loader_commit=%s\nsource_method_result=%s\nx86_descriptor_result=%s\n' \
	"$loader_commit" "$source_result" "$x86_result" > "$result/sources.txt"

clang-19 -target bpf -O2 -g -fshort-wchar \
	-fno-delete-null-pointer-checks -fno-builtin-wcslen \
	-S -emit-llvm "$root/experiments/kfifo-ir-capacity/dynamic_probe.bpf.c" \
	-o "$result/analysis-wrapper.ll"
clang-19 -target bpf -O0 -g -c \
	"$root/experiments/kfifo-ir-capacity/dynamic_probe.bpf.c" \
	-o "$result/layout.bpf.o"
python3 "$root/experiments/kfifo-descriptor-binding/generate.py" \
	"$result/layout.bpf.o" "$result/unbound" \
	--descriptor-object "$x86_result/kfifo-source-x86.o" \
	--pointer data=data --scalar in=produced --scalar out=consumed \
	> "$result/layout.log"
offset=$(python3 - "$result/unbound/binding-plan.json" <<'PY'
import json
import sys
plan = json.load(open(sys.argv[1]))
bindings = plan["pointers"]
assert len(bindings) == 1 and bindings[0]["descriptor"] == "data"
print(bindings[0]["state_offset"])
PY
)
clang++-19 -std=c++17 -O2 \
	"$root/experiments/kfifo-ir-capacity/extract.cpp" \
	$(llvm-config-19 --cxxflags --ldflags --libs core irreader analysis support --system-libs) \
	-o "$result/extract" > "$result/extract-build.log" 2>&1
"$result/extract" "$result/analysis-wrapper.ll" kfifo_dynamic \
	__kfifo_init state "$offset" > "$result/capacity.json"
capacity=$(python3 - "$result/capacity.json" <<'PY'
import json
import sys
data = json.load(open(sys.argv[1]))
assert data["extent_kind"] == "range_upper_bound"
assert data["capacity_upper_bound_bytes"] == 32
assert data["element_bytes"] == 2
print(data["capacity_upper_bound_bytes"])
PY
)
python3 "$root/experiments/kfifo-descriptor-binding/generate.py" \
	"$result/layout.bpf.o" "$result/checked" \
	--descriptor-object "$x86_result/kfifo-source-x86.o" \
	--pointer data=data --scalar in=produced --scalar out=consumed \
	--capacity "data=$capacity" > "$result/capacity-check.log"
if [ "$binding_mode" = generated ]; then
	clang-19 -target bpf -O2 -g -fshort-wchar \
		-fno-delete-null-pointer-checks -fno-builtin-wcslen \
		-DGENERATED_BINDING -I"$result/checked" \
		-S -emit-llvm "$root/experiments/kfifo-ir-capacity/dynamic_probe.bpf.c" \
		-o "$result/wrapper.ll"
	"$result/extract" "$result/wrapper.ll" kfifo_dynamic \
		__kfifo_init state "$offset" > "$result/execution-capacity.json"
	cmp "$result/capacity.json" "$result/execution-capacity.json"
else
	cp "$result/analysis-wrapper.ll" "$result/wrapper.ll"
fi

llvm-extract-19 --func=__kfifo_init -S \
	"$source_result/bsr/ctlz.ll" -o "$result/method.ll"
llvm-link-19 -S "$result/wrapper.ll" "$result/method.ll" \
	-o "$result/linked.ll"
opt-19 -inline-threshold=10000 -inline-cold-callsite-threshold=10000 \
	-passes='default<O2>' -S "$result/linked.ll" -o "$result/final.ll"
if grep -q 'call.*@__kfifo_init' "$result/final.ll"; then
	printf 'source init call remained after lowering\n' >&2
	exit 1
fi
grep -q 'llvm.ctlz' "$result/final.ll"
llc-19 -march=bpf -filetype=obj "$result/final.ll" \
	-o "$result/dynamic.raw.o" > "$result/codegen.log" 2>&1
llvm-objcopy-19 --remove-section=.export_symbol \
	--remove-section=.rel.export_symbol \
	"$result/dynamic.raw.o" "$work/root/opt/kfifo/dynamic.bpf.o"
cc -std=gnu11 -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$result/loader" -I"$root/kernel/include/uapi" \
	"$root/experiments/kfifo-ir-capacity/dynamic_runner.c" \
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
cp "$work/root/opt/kfifo/dynamic.bpf.o" "$result/dynamic.bpf.o"
cp "$work/root/bin/runner" "$result/runner"
sha256sum "$work/bzImage" "$result/analysis-wrapper.ll" \
	"$result/wrapper.ll" "$result/method.ll" \
	"$result/final.ll" "$result/dynamic.bpf.o" "$result/runner" \
	"$result/capacity.json" "$result/checked/binding-plan.json" \
	"$result/extract" > "$result/identity.txt"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$work/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 loglevel=0 panic=-1 kunit.enable=0' \
	-nographic -no-reboot > "$result/console.log" 2>&1
qemu_status=$?
set -e
grep 'KFIFO_DYNAMIC' "$result/console.log" > "$result/summary.txt" || true
printf 'qemu_status=%s\nbinding_mode=%s\n' "$qemu_status" \
	"$binding_mode" >> "$result/summary.txt"
cat "$result/summary.txt"
test "$qemu_status" -eq 1
grep -q 'KFIFO_DYNAMIC_EXEC_PASS sizes=2 calls=2 map_checks=2' \
	"$result/console.log"
