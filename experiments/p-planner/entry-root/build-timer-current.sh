#!/bin/sh
# Rebind the saved same-source timer closure to the current KOperation IDs.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
out=${1:-"$root/results/p-timer-root-20261002"}
mkdir -p "$out"
out=$(CDPATH='' cd -- "$out" && pwd)
old="$root/results/p-kop-20261001"
current="$root/results/p-funcinfo-current-20261002"
plugin="$old/metadata-ir-trial/line-pass-verified.so"
id() { awk -v key="$1" '$1 == key {print $2}' "$current/kop-ids.tsv"; }
export P_X86_TABLE="$root/experiments/p-planner/koperations-round-16/lowering-table.tsv"
export P_X86_KOP_XADD64_BTF_ID="$(id xadd64)"
export P_X86_KOP_ATOMIC64_BTF_ID="$(id atomic64)"
export P_X86_KOP_ATOMIC32_BTF_ID="$(id atomic32)"
export P_X86_KOP_BIT64_BTF_ID="$(id bit64)"
export P_X86_KOP_COMPILER_BARRIER_BTF_ID="$(id compiler_barrier)"
export P_X86_KOP_TZCNT64_BTF_ID="$(id tzcnt64)"
export P_X86_KOP_LOAD32_BTF_ID="$(id load32)"
export P_X86_KOP_CURRENT_TASK_BTF_ID="$(id current_task)"
export P_X86_KOP_CMP_MASK_BTF_ID="$(id cmp_mask)"
opt-18 -load-pass-plugin="$plugin" \
  -passes=p-x86-lower,p-x86-aggregate-imports,globaldce,verify \
  "$old/matching-image-20/work/hrtimer_active/entry.bc" -o "$out/p.bc"
U_BOUND_PAIRS="$root/results/u-imports-final-20261001/pairs.tsv" \
  opt-18 -load-pass-plugin="$root/results/p-planner-20261001/u-bound.so" \
  -passes=u-bound-imports,verify "$out/p.bc" -o "$out/u.bc"
llvm-link-18 "$out/u.bc" "$old/metadata-ir-trial/arena.ll" -o "$out/linked.bc"
opt-18 -load-pass-plugin="$root/results/m2-x86-20261001/arena-abi.so" \
  -passes=ebpfos-arena-abi,verify "$out/linked.bc" -o "$out/abi.bc"
opt-18 -load-pass-plugin="$plugin" \
  -passes=p-x86-coalesce-line-locations,verify \
  "$out/abi.bc" -o "$out/coalesced.bc"
clang-18 -target bpf -O2 -g -fshort-wchar -DP_ROOT_BYTES=80 -emit-llvm \
  -c "$root/tools/componentizer/plan/entry_root/map.c" -o "$out/map.bc"
llvm-link-18 "$out/coalesced.bc" "$out/map.bc" -o "$out/map-linked.bc"
clang++-18 -fPIC -shared -O2 -o "$out/entry-root.so" \
  "$root/tools/componentizer/plan/entry_root/pass.cpp" \
  $(llvm-config-18 --cxxflags --ldflags --libs core passes) -Wl,-z,defs
P_ROOT_TARGET=hrtimer_active P_ROOT_ARG_INDEX=0 \
  opt-18 -load-pass-plugin="$out/entry-root.so" -passes=p-entry-root,verify \
  "$out/map-linked.bc" -o "$out/root.bc"
object_ir="$out/root.bc"
if [ "${P_ROOT_INTERNALIZE_TARGET:-}" = 1 ]; then
  # LLVM 18 keeps the old global DI flag when IR linkage becomes internal.
  # Make BTF FUNC linkage match the ELF symbol; no instruction is edited.
  llvm-dis-18 "$out/root.bc" -o "$out/root.ll"
  python3 - "$out/root.ll" "$out/local-debug.ll" <<'PY'
from pathlib import Path
import sys

lines = Path(sys.argv[1]).read_text().splitlines(keepends=True)
hits = 0
for i, line in enumerate(lines):
    if 'DISubprogram(name: "hrtimer_active"' in line and 'spFlags: DISPFlagDefinition' in line:
        lines[i] = line.replace('spFlags: DISPFlagDefinition',
                                'spFlags: DISPFlagLocalToUnit | DISPFlagDefinition')
        hits += 1
assert hits == 1, hits
Path(sys.argv[2]).write_text(''.join(lines))
PY
  llvm-as-18 "$out/local-debug.ll" -o "$out/local-debug.bc"
  opt-18 -passes=verify -disable-output "$out/local-debug.bc"
  object_ir="$out/local-debug.bc"
fi
llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj "$object_ir" -o "$out/root.o"
llvm-objdump-18 -dr "$out/root.o" > "$out/root.disasm"
