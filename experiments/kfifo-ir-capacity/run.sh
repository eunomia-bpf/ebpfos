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
assert data["declared_bytes"] == 32 and data["element_bytes"] == 2
print(data["declared_bytes"])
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
		rg -q 'required 32 bytes, found 16' "$result/short-generator.log"
	fi
done

if "$result/extract" "$full/wrapper.ll" kfifo_lifecycle \
	__kfifo_init state 36 > "$result/wrong-offset.log" 2>&1; then
	printf 'wrong state offset unexpectedly accepted\n' >&2
	exit 1
fi
rg -q 'buffer does not trace to map value at expected offset' \
	"$result/wrong-offset.log"
sha256sum "$full/wrapper.ll" "$short/wrapper.ll" \
	"$full/layout-v5.bpf.o" "$short/layout-v6.bpf.o" \
	"$result/extract" > "$result/identity.txt"
printf 'IR_CAPACITY_PASS full=32 short=16 extracted=32 esize=2 wrong_offset=rejected\n' \
	| tee "$result/summary.txt"
