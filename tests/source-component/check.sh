#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${SOURCE_COMPONENT_KERNEL_OUT:?SOURCE_COMPONENT_KERNEL_OUT is required}
inventory=${SOURCE_COMPONENT_INVENTORY:?SOURCE_COMPONENT_INVENTORY is required}
output=${SOURCE_COMPONENT_OUT:?SOURCE_COMPONENT_OUT is required}
case "$output" in
	"$root"/.build/*) ;;
	*) echo "SOURCE_COMPONENT_OUT must stay under $root/.build" >&2; exit 2 ;;
esac
clang=${CLANG:-/usr/bin/clang}
llvm_link=${LLVM_LINK:-/usr/bin/llvm-link}
bpftool=${BPFTOOL:-"$root/kernel/tools/bpf/bpftool/bpftool"}
tool="$root/tools/component-gen/source_component.py"
test_tool="$root/tests/source-component/test_source_component.py"
saved_command_test="$root/tests/source-component/test_saved_command.py"
spec="$root/contracts/source-first/linux-lib-bcd.json"
effects="$root/tools/component-gen/source-effect-registry.json"
donor="$root/tools/component-gen/koperation-donor.json"
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-source-check.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM
export PYTHONPYCACHEPREFIX="$temporary/pycache"

test -s "$kernel_out/lib/.bcd.o.cmd"
test -s "$inventory"
test -x "$clang"
test -x "$llvm_link"
test -x "$bpftool"
python3 -m py_compile "$tool" "$test_tool" "$saved_command_test"
test -z "$(find "$root/tests/source-component" "$root/tools/component-gen" \
	-type f -name '*.pyc' -print -quit)"
python3 "$saved_command_test"

rm -rf -- "$temporary/package"
python3 "$tool" generate --root "$root" --kernel "$root/kernel" \
	--kernel-out "$kernel_out" --spec "$spec" --inventory "$inventory" \
	--effect-registry "$effects" --donor-manifest "$donor" \
	--output "$temporary/package" --clang "$clang" --llvm-link "$llvm_link" \
	--bpftool "$bpftool"
python3 "$tool" verify --root "$root" --kernel "$root/kernel" \
	--kernel-out "$kernel_out" --spec "$spec" --inventory "$inventory" \
	--effect-registry "$effects" --donor-manifest "$donor" \
	--output "$temporary/package" --clang "$clang" --llvm-link "$llvm_link" \
	--bpftool "$bpftool"
python3 "$test_tool" --root "$root" --tool "$tool" \
	--package "$temporary/package" --kernel-out "$kernel_out" \
	--inventory "$inventory" --effect-registry "$effects" \
	--donor-manifest "$donor" --clang "$clang" --llvm-link "$llvm_link" \
	--bpftool "$bpftool"
test -z "$(find "$root/tests/source-component" "$root/tools/component-gen" \
	-type f -name '*.pyc' -print -quit)"

rm -rf -- "$output"
mkdir -p "$(dirname "$output")"
cp -a "$temporary/package" "$output"
printf '%s\n' "SOURCE_COMPONENT_CHECK_PASS package=$output"
