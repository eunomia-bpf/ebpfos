#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${SOURCE_COMPONENT_GRAPH_KERNEL_OUT:?SOURCE_COMPONENT_GRAPH_KERNEL_OUT is required}
inventory=${SOURCE_COMPONENT_GRAPH_INVENTORY:?SOURCE_COMPONENT_GRAPH_INVENTORY is required}
output=${SOURCE_COMPONENT_GRAPH_OUT:?SOURCE_COMPONENT_GRAPH_OUT is required}
case "$output" in /*) ;; *) output="$root/$output" ;; esac
case "$output" in
	"$root"/.build/*) ;;
	*) echo "SOURCE_COMPONENT_GRAPH_OUT must stay under $root/.build" >&2; exit 2 ;;
esac
clang=${CLANG:-/usr/bin/clang}
llvm_extract=${LLVM_EXTRACT:-/usr/bin/llvm-extract}
llvm_link=${LLVM_LINK:-/usr/bin/llvm-link}
bpftool=${BPFTOOL:-"$root/kernel/tools/bpf/bpftool/bpftool"}
hold_iterations=${SOURCE_COMPONENT_GRAPH_TEST_HOLD_ITERATIONS:-0}
tool="$root/tools/component-gen/source_component_graph.py"
test_tool="$root/tests/source-component-graph/test_source_component_graph.py"
spec="$root/contracts/source-first/linux-zstd-error-graph.json"
root_contract="$root/contracts/platform/executor-root-regression.json"
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-source-graph-check.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM
export PYTHONPYCACHEPREFIX="$temporary/pycache"

test -s "$kernel_out/lib/zstd/common/.zstd_common.o.cmd"
test -s "$kernel_out/lib/zstd/.zstd_decompress_module.o.cmd"
test -s "$kernel_out/vmlinux"
test -s "$inventory"
test -x "$clang"
test -x "$llvm_extract"
test -x "$llvm_link"
test -x "$bpftool"
python3 -m py_compile "$tool" "$test_tool"
python3 "$tool" generate --root "$root" --kernel "$root/kernel" \
	--kernel-out "$kernel_out" --spec "$spec" --inventory "$inventory" \
	--root-contract "$root_contract" --output "$temporary/package" \
	--clang "$clang" --llvm-extract "$llvm_extract" \
	--llvm-link "$llvm_link" --bpftool "$bpftool" \
	--test-hold-iterations "$hold_iterations"
python3 "$tool" verify --root "$root" --kernel "$root/kernel" \
	--kernel-out "$kernel_out" --spec "$spec" --inventory "$inventory" \
	--root-contract "$root_contract" --output "$temporary/package" \
	--clang "$clang" --llvm-extract "$llvm_extract" \
	--llvm-link "$llvm_link" --bpftool "$bpftool" \
	--test-hold-iterations "$hold_iterations"
python3 "$test_tool" --root "$root" --tool "$tool" \
	--package "$temporary/package" --kernel-out "$kernel_out" \
	--inventory "$inventory" --spec "$spec" --root-contract "$root_contract" \
	--clang "$clang" --llvm-extract "$llvm_extract" \
	--llvm-link "$llvm_link" --bpftool "$bpftool" \
	--test-hold-iterations "$hold_iterations"
test -z "$(find "$root/tests/source-component-graph" "$root/tools/component-gen" \
	-type f -name '*.pyc' -print -quit)"
test ! -e "$output"
mkdir -p "$(dirname "$output")"
cp -a "$temporary/package" "$output"
printf '%s\n' "SOURCE_COMPONENT_GRAPH_CHECK_PASS package=$output"
