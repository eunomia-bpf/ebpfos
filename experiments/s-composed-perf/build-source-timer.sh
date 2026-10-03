#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
abi=$(realpath "${1:?lowered source ABI module required}")
symbol=${2:?source symbol required}
out=${3:?build directory required}
calls=${4:-32}
mkdir -p "$out"
out=$(cd "$out" && pwd)
clang++ "$root/experiments/s-composed-perf/time-source.cpp" -o "$out/time-source" \
  $(llvm-config --cxxflags --ldflags --libs core irreader bitwriter) -Wl,-z,defs \
  > "$out/timer-build.log" 2>&1
"$out/time-source" --calls "$calls" --input "$abi" --symbol "$symbol" --out "$out/timed.bc"
opt -passes='internalize,function(dce),globaldce,verify' \
  -internalize-public-api-list=s_source_entry,f_probe_license,p_entry_root,ebpfos_component_arena \
  "$out/timed.bc" -o "$out/final.bc"
if ! llc -mtriple=bpf -mcpu=v3 -filetype=obj "$out/final.bc" -o "$out/source-direct.o" \
    > "$out/llc.log" 2>&1; then
  rg -q 'Not supported instr: <MCInst 26>' "$out/llc.log"
  llc -mtriple=bpf -mcpu=v3 -filetype=asm "$out/final.bc" -o "$out/source-direct.s" \
    > "$out/assembly.log" 2>&1
  python3 - "$root" "$out/source-direct.s" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1])/'tools/componentizer/whole_kernel'))
from run import canonicalize_bpf_assembly
print('canonicalized_mov32=', canonicalize_bpf_assembly(Path(sys.argv[2])))
PY
  llvm-mc -triple=bpf -mcpu=v3 -filetype=obj "$out/source-direct.s" -o "$out/source-direct.o" \
    > "$out/assembler.log" 2>&1
fi
llvm-objdump -dr "$out/source-direct.o" > "$out/disassembly.txt"
printf '%s\n' "$calls" > "$out/calls.txt"
