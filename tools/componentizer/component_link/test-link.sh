#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
build=$root/.build/lk-component-linker/host-test
mkdir -p "$build"
sh "$root/tools/componentizer/component_link/build.sh" "$build/link"
cat > "$build/input.c" <<'C'
static __attribute__((noinline)) unsigned long long shared(unsigned long long x) { return x + 7; }
__attribute__((noinline)) unsigned long long first(unsigned long long x) { return shared(x) + 1; }
__attribute__((noinline)) unsigned long long second(unsigned long long x) { return shared(x) + 2; }
C
clang -O2 -g -emit-llvm -c "$build/input.c" -o "$build/input.bc"
printf '%s\n' first second shared > "$build/members.txt"
"$build/link" --input "$build/input.bc" --members "$build/members.txt" \
  --scalar-diagnostic --out "$build/linked.bc" --graph "$build/calls.tsv"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$build/linked.bc" -o "$build/linked.o"
llvm-objdump -dr "$build/linked.o" > "$build/disassembly.txt"
printf '%s\n' first second > "$build/import-members.txt"
"$build/link" --input "$build/input.bc" --members "$build/import-members.txt" \
  --scalar-diagnostic --out "$build/import.bc" --graph "$build/imports.tsv"
llvm-dis "$build/import.bc" -o "$build/import.ll"
python3 - "$build" <<'PY'
import csv, pathlib, sys
folder = pathlib.Path(sys.argv[1])
calls = list(csv.DictReader((folder/'calls.tsv').open(), delimiter='\t'))
assert {r['caller'] for r in calls if r['callee']=='shared' and r['kind']=='compiled_direct' and r['caller']!='lk_diagnostic'} == {'first', 'second'}
assembly = (folder/'disassembly.txt').read_text()
assert assembly.count('<shared>:') == 1
assert assembly.count('R_BPF_64_32\tshared') == 3  # Two members and the selector entry.
imports = list(csv.DictReader((folder/'imports.tsv').open(), delimiter='\t'))
assert {r['caller'] for r in imports if r['callee']=='shared' and r['kind']=='import_boundary'} == {'first', 'second'}
assert 'define ' not in next(l for l in (folder/'import.ll').read_text().splitlines() if '@shared(' in l and ('declare ' in l or 'define ' in l))
PY
echo LK_LINK_HOST_PASS
