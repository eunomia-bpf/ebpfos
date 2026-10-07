#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
build=$root/.build/u-endstate-compiler/link-host-test
mkdir -p "$build"
sh "$root/tools/componentizer/component_link/build.sh" "$build/link"
cat > "$build/input.c" <<'C'
static __attribute__((noinline)) unsigned long shared(unsigned long x) { return x + 7; }
__attribute__((noinline)) unsigned long first(unsigned long x) { return shared(x) + 1; }
__attribute__((noinline)) unsigned long second(unsigned long x) { return shared(x) + 2; }
C
clang -O2 -g -emit-llvm -c "$build/input.c" -o "$build/input.bc"
printf '%s\n' first second shared > "$build/members.txt"
"$build/link" --input "$build/input.bc" --members "$build/members.txt" \
  --out "$build/linked.bc" --graph "$build/calls.tsv"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$build/linked.bc" -o "$build/linked.o"
llvm-objdump -dr "$build/linked.o" > "$build/disassembly.txt"
llvm-dis "$build/linked.bc" -o "$build/linked.ll"
printf '%s\n' shared > "$build/static-members.txt"
"$build/link" --input "$build/input.bc" --members "$build/members.txt" \
  --static-members "$build/static-members.txt" --entry first --entry second \
  --out "$build/static.bc" --graph "$build/static.tsv"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$build/static.bc" -o "$build/static.o"
llvm-dis "$build/static.bc" -o "$build/static.ll"
printf '%s\n' first second > "$build/import-members.txt"
"$build/link" --input "$build/input.bc" --members "$build/import-members.txt" \
  --out "$build/import.bc" --graph "$build/imports.tsv"
llvm-dis "$build/import.bc" -o "$build/import.ll"
cat > "$build/driver.c" <<'C'
#include <stdio.h>
extern unsigned long first(unsigned long), second(unsigned long);
int main(void) {
  for (unsigned long x=0; x<10000; ++x)
    if (first(x)!=x+8 || second(x)!=x+9) return 1;
  puts("LK_LINK_HOST_PASS 20000 compiled calls; BPF codegen; no KVM claim");
}
C
clang "$build/linked.bc" "$build/driver.c" -o "$build/host"
"$build/host"
python3 - "$build" <<'PY'
import csv, pathlib, sys
folder=pathlib.Path(sys.argv[1])
rows=list(csv.DictReader((folder/'calls.tsv').open(),delimiter='\t'))
assert {(r['caller'],r['callee'],r['kind']) for r in rows}=={('first','shared','compiled_direct'),('second','shared','compiled_direct')}
assert (folder/'disassembly.txt').read_text().count('<shared>:')==1
assert next(l for l in (folder/'static.ll').read_text().splitlines() if l.startswith('define ') and '@shared(' in l).startswith('define internal ')
rows=list(csv.DictReader((folder/'imports.tsv').open(),delimiter='\t'))
assert {(r['caller'],r['callee'],r['kind']) for r in rows}=={('first','shared','import_boundary'),('second','shared','import_boundary')}
assert any(l.startswith('declare ') and '@shared(' in l for l in (folder/'import.ll').read_text().splitlines())
assert '.ksyms' not in (folder/'import.ll').read_text()
PY
