#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
out=${1:?build output directory required}
mkdir -p "$out"
sh "$root/tools/componentizer/compose/build.sh" "$out/link"
clang -target bpf -O2 -g -emit-llvm -c "$root/experiments/s-composed-perf/caller.bpf.c" -o "$out/caller.bc"
clang -target bpf -O2 -g -emit-llvm -c "$root/experiments/s-composed-perf/callee.c" -o "$out/callee.bc"
"$out/link" --root "$out/caller.bc" --provider "$out/callee.bc" --out "$out/direct.bc" --graph "$out/calls.tsv" 2> "$out/link.log"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$out/direct.bc" -o "$out/direct.o"
llvm-objdump -dr "$out/direct.o" > "$out/disassembly.txt"
clang -target bpf -O2 -g -DS_INLINE_CONTROL -c "$root/experiments/s-composed-perf/caller.bpf.c" -o "$out/inline.o"
python3 - "$out" <<'PY'
from pathlib import Path
import csv, sys
out = Path(sys.argv[1])
rows = list(csv.DictReader((out / 'calls.tsv').open(), delimiter='\t'))
assert {'caller': 's_entry', 'callee': 's_mix', 'kind': 'compiled_direct'} in rows
assert 'R_BPF_64_32' in (out / 'disassembly.txt').read_text()
assert '<s_mix>:' in (out / 'disassembly.txt').read_text()
PY
# LLVM allows opaque-pointer call bitcasts; reject incompatible symbol ABIs.
cat > "$out/bad.ll" <<'IR'
target triple = "bpf"
define i32 @s_mix(i32 %x) {
  ret i32 %x
}
IR
# Use the caller's layout so this exercises the ABI mismatch itself.
llvm-dis "$out/caller.bc" -o "$out/caller.ll"
python3 - "$out" <<'PY'
from pathlib import Path
import sys
out = Path(sys.argv[1])
layout = next(l for l in (out/'caller.ll').read_text().splitlines() if l.startswith('target datalayout'))
p = out/'bad.ll'
p.write_text(layout+'\n'+p.read_text())
PY
if "$out/link" --root "$out/caller.bc" --provider "$out/bad.ll" --out "$out/bad.bc" --graph "$out/bad.tsv" 2> "$out/bad.log"; then
  echo 'ABI mismatch unexpectedly linked' >&2
  exit 1
fi
rg -q 'incompatible compiled call ABI' "$out/bad.log"
echo "S_LINK_HOST_PASS $out"
