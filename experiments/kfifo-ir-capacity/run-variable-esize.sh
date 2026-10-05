#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
x86_result=$(realpath "${1:?x86 descriptor result required}")
result=$(realpath -m "${2:?result directory required}")
mkdir -p "$result"
probe="$root/experiments/kfifo-ir-capacity/variable_esize_probe.bpf.c"

clang-19 -target bpf -O2 -g -fshort-wchar \
	-fno-delete-null-pointer-checks -fno-builtin-wcslen \
	-S -emit-llvm "$probe" -o "$result/analysis-wrapper.ll"
clang-19 -target bpf -O0 -g -c "$probe" -o "$result/layout.bpf.o"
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
"$result/extract" "$result/analysis-wrapper.ll" kfifo_variable_esize \
	__kfifo_init state "$offset" > "$result/capacity.json"
capacity=$(python3 - "$result/capacity.json" <<'PY'
import json
import sys
data = json.load(open(sys.argv[1]))
assert data["capacity_upper_bound_bytes"] == 32
assert data["extent_kind"] == "range_upper_bound"
assert data["element_bytes"] == 2
assert data["element_kind"] == "range_upper_bound"
print(data["capacity_upper_bound_bytes"])
PY
)
python3 "$root/experiments/kfifo-descriptor-binding/generate.py" \
	"$result/layout.bpf.o" "$result/checked" \
	--descriptor-object "$x86_result/kfifo-source-x86.o" \
	--pointer data=data --scalar in=produced --scalar out=consumed \
	--capacity "data=$capacity" > "$result/capacity-check.log"
clang-19 -target bpf -O2 -g -fshort-wchar \
	-fno-delete-null-pointer-checks -fno-builtin-wcslen \
	-DGENERATED_BINDING -I"$result/checked" \
	-S -emit-llvm "$probe" -o "$result/wrapper.ll"
"$result/extract" "$result/wrapper.ll" kfifo_variable_esize \
	__kfifo_init state "$offset" > "$result/execution-capacity.json"
cmp "$result/capacity.json" "$result/execution-capacity.json"

clang-19 -target bpf -O2 -g -DUNBOUNDED_ESIZE -S -emit-llvm \
	"$probe" -o "$result/unbounded-esize.ll"
if "$result/extract" "$result/unbounded-esize.ll" kfifo_variable_esize \
	__kfifo_init state "$offset" > "$result/unbounded-esize.log" 2>&1; then
	printf 'unbounded element size unexpectedly accepted\n' >&2
	exit 1
fi
grep -q 'unbounded or zero element size at call site' \
	"$result/unbounded-esize.log"
sha256sum "$result/analysis-wrapper.ll" "$result/wrapper.ll" \
	"$result/layout.bpf.o" "$result/checked/binding-plan.json" \
	"$result/extract" > "$result/identity.txt"
printf 'KFIFO_VARIABLE_ESIZE_IR_PASS byte_bound=32 element_bound=2 values=1,2 unbounded=rejected\n' \
	| tee "$result/summary.txt"
