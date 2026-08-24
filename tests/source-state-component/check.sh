#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${SOURCE_STATE_KERNEL_OUT:?SOURCE_STATE_KERNEL_OUT is required}
inventory=${SOURCE_STATE_INVENTORY:?SOURCE_STATE_INVENTORY is required}
output=${SOURCE_STATE_OUT:?SOURCE_STATE_OUT is required}
mutable_output=$(dirname "$output")/linux-lib-sys-info-mutable
case "$output" in
	"$root"/.build/*) ;;
	*) echo "SOURCE_STATE_OUT must stay under $root/.build" >&2; exit 2 ;;
esac
clang=${CLANG:-/usr/bin/clang-18}
bpftool=${BPFTOOL:-"$root/kernel/tools/bpf/bpftool/bpftool"}
tool="$root/tools/component-gen/source_state_component.py"
test_tool="$root/tests/source-state-component/test_source_state_component.py"
spec="$root/contracts/source-first/linux-lib-bitrev-state.json"
mutable_spec="$root/contracts/source-first/linux-lib-sys-info-mutable-state.json"
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-source-state.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM
export PYTHONPYCACHEPREFIX="$temporary/pycache"

test -s "$kernel_out/lib/.bitrev.o.cmd"
test -s "$kernel_out/lib/.sys_info.o.cmd"
test -s "$kernel_out/vmlinux"
test -s "$inventory"
test -x "$clang"
test -x "$bpftool"
python3 -m py_compile "$tool" "$test_tool"
test -z "$(find "$root/tests/source-state-component" "$root/tools/component-gen" \
	-type f -name '*.pyc' -print -quit)"

python3 "$tool" generate --root "$root" --kernel "$root/kernel" \
	--kernel-out "$kernel_out" --spec "$spec" --inventory "$inventory" \
	--output "$temporary/package" --clang "$clang" --bpftool "$bpftool"
python3 "$tool" verify --root "$root" --kernel "$root/kernel" \
	--kernel-out "$kernel_out" --spec "$spec" --inventory "$inventory" \
	--output "$temporary/package" --clang "$clang" --bpftool "$bpftool"
python3 "$tool" generate --root "$root" --kernel "$root/kernel" \
	--kernel-out "$kernel_out" --spec "$mutable_spec" --inventory "$inventory" \
	--output "$temporary/mutable-package" --clang "$clang" --bpftool "$bpftool"
python3 "$tool" verify --root "$root" --kernel "$root/kernel" \
	--kernel-out "$kernel_out" --spec "$mutable_spec" --inventory "$inventory" \
	--output "$temporary/mutable-package" --clang "$clang" --bpftool "$bpftool"
python3 "$test_tool" --root "$root" --tool "$tool" \
	--package "$temporary/package" --mutable-package "$temporary/mutable-package" \
	--kernel-out "$kernel_out" \
	--inventory "$inventory" --clang "$clang" --bpftool "$bpftool"
test -z "$(find "$root/tests/source-state-component" "$root/tools/component-gen" \
	-type f -name '*.pyc' -print -quit)"

rm -rf -- "$output"
mkdir -p "$(dirname "$output")"
cp -a "$temporary/package" "$output"
rm -rf -- "$mutable_output"
cp -a "$temporary/mutable-package" "$mutable_output"
printf '%s\n' "SOURCE_STATE_COMPONENT_CHECK_PASS package=$output mutable_package=$mutable_output"
