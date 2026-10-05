#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
full=$(realpath "${1:?KVM result with 32-byte state required}")
short=$(realpath "${2:?KVM result with 16-byte state required}")
result=$(realpath -m "${3:?result directory required}")
mkdir -p "$result"

clang++-19 -std=c++17 -O2 \
	"$root/experiments/kfifo-ir-capacity/extract.cpp" \
	$(llvm-config-19 --cxxflags --ldflags --libs core irreader analysis support --system-libs) \
	-o "$result/extract" > "$result/build.log" 2>&1

for variant in full short; do
	case "$variant" in
		full) source_result=$full; state_object="$full/layout-v5.bpf.o" ;;
		short) source_result=$short; state_object="$short/layout-v6.bpf.o" ;;
	esac
	offset=$(python3 - "$source_result/binding-plan.json" <<'PY'
import json
import sys
plan = json.load(open(sys.argv[1]))
bindings = plan["pointers"]
assert len(bindings) == 1 and bindings[0]["descriptor"] == "data"
print(bindings[0]["state_offset"])
PY
)
	"$result/extract" "$source_result/wrapper.ll" kfifo_lifecycle \
		__kfifo_init state "$offset" > "$result/$variant-capacity.json"
	capacity=$(python3 - "$result/$variant-capacity.json" <<'PY'
import json
import sys
data = json.load(open(sys.argv[1]))
assert data["capacity_upper_bound_bytes"] == 32
assert data["element_bytes"] == 2 and data["extent_kind"] == "constant"
print(data["capacity_upper_bound_bytes"])
PY
)
	if [ "$variant" = full ]; then
		python3 "$root/experiments/kfifo-descriptor-binding/generate.py" \
			"$state_object" "$result/full-binding" \
			--descriptor-object "$source_result/kfifo-source-x86.o" \
			--pointer data=data --scalar in=produced --scalar out=consumed \
			--capacity "data=$capacity" > "$result/full-generator.log"
	else
		if python3 "$root/experiments/kfifo-descriptor-binding/generate.py" \
			"$state_object" "$result/short-binding" \
			--descriptor-object "$source_result/kfifo-source-x86.o" \
			--pointer data=data --scalar in=produced --scalar out=consumed \
			--capacity "data=$capacity" > "$result/short-generator.log" 2>&1; then
			printf 'short target unexpectedly accepted\n' >&2
			exit 1
		fi
		grep -q 'required 32 bytes, found 16' "$result/short-generator.log"
	fi
done

clang-19 -target bpf -O2 -g -S -emit-llvm \
	"$root/experiments/kfifo-ir-capacity/dynamic_probe.bpf.c" \
	-o "$result/dynamic.ll"
clang-19 -target bpf -O0 -g -c \
	"$root/experiments/kfifo-ir-capacity/dynamic_probe.bpf.c" \
	-o "$result/dynamic-layout.bpf.o"
"$result/extract" "$result/dynamic.ll" kfifo_dynamic \
	__kfifo_init state 20 > "$result/dynamic-capacity.json"
dynamic_capacity=$(python3 - "$result/dynamic-capacity.json" <<'PY'
import json
import sys
data = json.load(open(sys.argv[1]))
assert data["capacity_upper_bound_bytes"] == 32
assert data["element_bytes"] == 2 and data["extent_kind"] == "range_upper_bound"
print(data["capacity_upper_bound_bytes"])
PY
)
python3 "$root/experiments/kfifo-descriptor-binding/generate.py" \
	"$result/dynamic-layout.bpf.o" "$result/dynamic-binding" \
	--descriptor-object "$full/kfifo-source-x86.o" \
	--pointer data=data --scalar in=produced --scalar out=consumed \
	--capacity "data=$dynamic_capacity" > "$result/dynamic-generator.log"
clang-19 -target bpf -O2 -g -DUNBOUNDED_SIZE -S -emit-llvm \
	"$root/experiments/kfifo-ir-capacity/dynamic_probe.bpf.c" \
	-o "$result/unbounded.ll"
if "$result/extract" "$result/unbounded.ll" kfifo_dynamic \
	__kfifo_init state 20 > "$result/unbounded.log" 2>&1; then
	printf 'unbounded size unexpectedly accepted\n' >&2
	exit 1
fi
grep -q 'unbounded byte extent at call site' "$result/unbounded.log"

if "$result/extract" "$full/wrapper.ll" kfifo_lifecycle \
	__kfifo_init state 36 > "$result/wrong-offset.log" 2>&1; then
	printf 'wrong state offset unexpectedly accepted\n' >&2
	exit 1
fi
grep -q 'buffer does not trace to map value at expected offset' \
	"$result/wrong-offset.log"
sha256sum "$full/wrapper.ll" "$short/wrapper.ll" \
	"$result/dynamic.ll" "$result/unbounded.ll" \
	"$full/layout-v5.bpf.o" "$short/layout-v6.bpf.o" \
	"$result/extract" > "$result/identity.txt"
printf 'IR_CAPACITY_PASS constant=32 dynamic_max=32 short=16 esize=2 wrong_offset=rejected unbounded=rejected\n' \
	| tee "$result/summary.txt"
