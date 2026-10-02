#!/bin/sh
# SPDX-License-Identifier: MIT
# Paired stock-verifier diagnostic for one unchanged source-function closure.
set -eu
if [ "$#" -ne 9 ]; then
	echo "usage: $0 UNIT_BC FUNCTION ARG_INDEX ROOT_BYTES IMAGE PASS_DIR TABLE PAIRS RESULT" >&2
	exit 2
fi
unit=$1 function=$2 index=$3 bytes=$4 image=$5 passes=$6 table=$7 pairs=$8 result=$9
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
case "$index" in
	first-output) ;;
	''|*[!0-9]*) echo "argument index must be decimal or first-output" >&2; exit 2 ;;
esac
case "$bytes" in
	''|*[!0-9]*) echo "root bytes must be decimal" >&2; exit 2 ;;
esac
test "$bytes" -gt 0 && test "$bytes" -le 4096
mkdir -p "$result"
result=$(CDPATH='' cd -- "$result" && pwd)
work=$(mktemp -d "${TMPDIR:-/tmp}/component-entry-root.XXXXXX")
trap 'rm -rf -- "$work"' EXIT HUP INT TERM
sha256sum "$unit" "$image" "$passes/f.so" "$passes/p.so" "$passes/u.so" \
	"$passes/abi.so" "$table" "$pairs" > "$result/inputs.sha256"
if [ -n "${ENTRY_ROOT_KOP_IDS:-}" ]; then
	sha256sum "$ENTRY_ROOT_KOP_IDS" >> "$result/inputs.sha256"
	while IFS="$(printf '\t')" read -r name value; do
		case "$name" in
			''|*[!a-zA-Z0-9_]*) echo "invalid KOperation name" >&2; exit 2 ;;
		esac
		case "$value" in
			''|*[!0-9]*) echo "invalid KOperation ID" >&2; exit 2 ;;
		esac
		upper=$(printf '%s' "$name" | tr '[:lower:]' '[:upper:]')
		export "P_X86_KOP_${upper}_BTF_ID=$value"
	done < "$ENTRY_ROOT_KOP_IDS"
fi
clang --version | head -1 > "$result/compiler.txt"
F_COMPONENT_MODE=closure F_COMPONENT_FUNCTION="$function" F_ENTRY_SECTION=syscall \
	opt -load-pass-plugin="$passes/f.so" -passes=f-unit,verify \
	"$unit" -o "$work/entry.bc" > "$result/entry.log" 2>&1
clang++-18 -fPIC -shared -O2 -o "$work/root.so" \
	"$root/tools/componentizer/plan/entry_root/pass.cpp" \
	$(llvm-config-18 --cxxflags --ldflags --libs core passes transformutils) \
	-Wl,-z,defs > "$result/root-build.log" 2>&1
clang-18 -target bpf -O2 -g -fshort-wchar -DP_ROOT_BYTES="$bytes" \
	-emit-llvm -c "$root/tools/componentizer/plan/entry_root/map.c" \
	-o "$work/map.bc" > "$result/map-build.log" 2>&1
for arm in control root; do
	mkdir "$work/$arm"
	if [ "$arm" = root ]; then
		llvm-link-18 "$work/entry.bc" "$work/map.bc" \
			-o "$work/$arm/linked-entry.bc" > "$result/link-entry.log" 2>&1
		P_ROOT_TARGET="$function" P_ROOT_ARG_INDEX="$index" \
			P_ROOT_BYTES="$bytes" \
			P_ROOT_INTERNALIZE_TARGET=1 \
			opt -load-pass-plugin="$work/root.so" -passes=p-entry-root,verify \
			"$work/$arm/linked-entry.bc" -o "$work/$arm/source.bc" \
			> "$result/root.log" 2>&1
	else
		cp "$work/entry.bc" "$work/$arm/source.bc"
	fi
	P_X86_TABLE="$table" opt -load-pass-plugin="$passes/p.so" \
		-passes=p-x86-lower,p-x86-aggregate-imports,globaldce,verify \
		"$work/$arm/source.bc" -o "$work/$arm/p.bc" > "$result/$arm-p.log" 2>&1
	U_BOUND_PAIRS="$pairs" opt -load-pass-plugin="$passes/u.so" \
		-passes=u-bound-imports,verify "$work/$arm/p.bc" \
		-o "$work/$arm/u.bc" > "$result/$arm-u.log" 2>&1
	llvm-link "$work/$arm/u.bc" "$passes/arena.ll" \
		-o "$work/$arm/linked.bc" > "$result/$arm-link.log" 2>&1
	opt -load-pass-plugin="$passes/abi.so" \
		-passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,ebpfos-arena-abi,verify \
		"$work/$arm/linked.bc" -o "$work/$arm/abi.bc" \
		> "$result/$arm-abi.log" 2>&1
	if ! llc -mtriple=bpf -mcpu=v3 -filetype=obj "$work/$arm/abi.bc" \
		-o "$work/$arm.o" > "$result/$arm-codegen.log" 2>&1; then
		llc -mtriple=bpf -mcpu=v3 -filetype=asm "$work/$arm/abi.bc" \
			-o "$work/$arm.s" > "$result/$arm-asm.log" 2>&1
		sed -E 's/^([[:space:]]*)r([0-9]+) = w([0-9]+)([[:space:]]*(#.*)?)$/\1w\2 = w\3\4/' \
			"$work/$arm.s" > "$work/$arm-fixed.s"
		llvm-mc -triple=bpf -mcpu=v3 -filetype=obj "$work/$arm-fixed.s" \
			-o "$work/$arm.o" > "$result/$arm-mc.log" 2>&1
	fi
	python3 "$root/tools/componentizer/whole_kernel/normalize_btf_ext.py" \
		"$work/$arm.o" "$result/$arm.o" > "$result/$arm-btf.log" 2>&1
done
python3 - "$result" <<'PY'
import json
import pathlib
import sys
out = pathlib.Path(sys.argv[1])
(out / "cases.json").write_text(json.dumps([
    {"unit": arm, "function": "unit", "mode": "closure",
     "object": str(out / (arm + ".o"))}
    for arm in ("control", "root")]) + "\n")
PY
F_USE_L1=1 F_CASE_TIMEOUT=60 \
	sh "$root/experiments/f-per-function/run-kvm.sh" "$result" "$image" \
		> "$result/driver.log" 2>&1 || :
grep -q '^F_GUEST_END' "$result/guest.log"
python3 - "$result/guest.log" <<'PY'
import re
import sys
text = open(sys.argv[1], errors="replace").read()
for arm, verdict, detail in (("control", "FAIL", "invalid mem access 'scalar'"),
                            ("root", "PASS", "LOAD_RESULT 0")):
    match = re.search(r"F_CASE_BEGIN " + arm +
                      r"__unit__closure(.*?)F_CASE_END " + arm +
                      r"__unit__closure", text, re.S)
    if (not match or not re.search(r"PROGRAM f_probe_entry " + verdict, match[1])
            or detail not in match[1]):
        raise SystemExit(f"{arm} did not reach expected {verdict} verdict")
print("COMPONENT_ENTRY_ROOT_PASS control=reject root=admit")
PY
