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
__attribute__((section("raw_tracepoint/first"), used)) int entry_first(unsigned long long *ctx) { *ctx = first(*ctx); return 0; }
__attribute__((section("raw_tracepoint/second"), used)) int entry_second(unsigned long long *ctx) { *ctx = second(*ctx); return 0; }
char test_license[] __attribute__((section("license"), used)) = "GPL";
C
clang -O2 -g -fvisibility=hidden -emit-llvm -c "$build/input.c" -o "$build/input.bc"
printf '%s\n' first second shared > "$build/members.txt"
clang -O2 -emit-llvm -c "$build/input.c" -o "$build/untyped.bc"
if "$build/link" --input "$build/untyped.bc" --members "$build/members.txt" \
  --scalar-diagnostic --out "$build/untyped-out.bc" --graph "$build/untyped.tsv" \
  > "$build/untyped.log" 2>&1; then
  echo 'untyped members unexpectedly accepted' >&2
  exit 1
fi
rg -q 'member lacks BTF source signature:' "$build/untyped.log"
"$build/link" --input "$build/input.bc" --members "$build/members.txt" \
  --scalar-diagnostic --out "$build/linked.bc" --graph "$build/calls.tsv"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$build/linked.bc" -o "$build/linked.o"
llvm-objdump -dr "$build/linked.o" > "$build/disassembly.txt"
llvm-readelf --symbols "$build/linked.o" > "$build/symbols.txt"
printf '%s\n' shared > "$build/static-members.txt"
"$build/link" --input "$build/input.bc" --members "$build/members.txt" \
  --scalar-entries --static-members "$build/static-members.txt" \
  --out "$build/static.bc" --graph "$build/static.tsv" --layout "$build/static-layout.tsv"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$build/static.bc" -o "$build/static.o"
llvm-dis "$build/static.bc" -o "$build/static.ll"
printf '%s\n' first second > "$build/import-members.txt"
"$build/link" --input "$build/input.bc" --members "$build/import-members.txt" \
  --scalar-diagnostic --out "$build/import.bc" --graph "$build/imports.tsv"
llvm-dis "$build/import.bc" -o "$build/import.ll"
"$build/link" --input "$build/input.bc" --members "$build/members.txt" \
  --entry entry_first --entry entry_second --out "$build/entries.bc" \
  --graph "$build/entries.tsv" --layout "$build/layout.tsv"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$build/entries.bc" -o "$build/entries.o"
llvm-objdump -dr "$build/entries.o" > "$build/entries.txt"
"$build/link" --input "$build/input.bc" --members "$build/members.txt" \
  --scalar-entries --out "$build/scalar.bc" --graph "$build/scalar.tsv" \
  --layout "$build/scalar-layout.tsv"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$build/scalar.bc" -o "$build/scalar.o"
printf '%s\n' shared > "$build/stubs.txt"
"$build/link" --input "$build/input.bc" --members "$build/members.txt" \
  --entry entry_first --entry entry_second --stub-imports "$build/stubs.txt" \
  --out "$build/stubs.bc" --graph "$build/stubs.tsv"
llvm-dis "$build/stubs.bc" -o "$build/stubs.ll"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$build/stubs.bc" -o "$build/stubs.o"
python3 - "$build" <<'PY'
import csv, pathlib, re, sys
folder = pathlib.Path(sys.argv[1])
calls = list(csv.DictReader((folder/'calls.tsv').open(), delimiter='\t'))
assert {r['caller'] for r in calls if r['callee']=='shared' and r['kind']=='compiled_direct' and r['caller']!='lk_diagnostic'} == {'first', 'second'}
assembly = (folder/'disassembly.txt').read_text()
assert assembly.count('<shared>:') == 1
assert assembly.count('R_BPF_64_32\tshared') == 3  # Two members and the selector entry.
symbols = (folder/'symbols.txt').read_text()
assert re.search(r'FUNC\s+GLOBAL\s+DEFAULT\s+\d+\s+first', symbols)
static = {r['function']: r for r in csv.DictReader((folder/'static-layout.tsv').open(), delimiter='\t')}
assert static['shared']['policy'] == 'static' and static['first']['policy'] == 'global'
assert re.search(r'^define internal .*@shared\(', (folder/'static.ll').read_text(), re.M)
imports = list(csv.DictReader((folder/'imports.tsv').open(), delimiter='\t'))
assert {r['caller'] for r in imports if r['callee']=='shared' and r['kind']=='import_boundary'} == {'first', 'second'}
assert 'define ' not in next(l for l in (folder/'import.ll').read_text().splitlines() if '@shared(' in l and ('declare ' in l or 'define ' in l))
entries = (folder/'entries.txt').read_text()
assert 'raw_tracepoint/first' in entries and 'raw_tracepoint/second' in entries
assert entries.count('<shared>:') == 1
layout = {r['function']: r for r in csv.DictReader((folder/'layout.tsv').open(), delimiter='\t')}
assert layout['shared']['entry_programs'] == '2'
assert layout['shared']['entry_users'] == 'entry_first,entry_second'
scalar = {r['function']: r for r in csv.DictReader((folder/'scalar-layout.tsv').open(), delimiter='\t')}
assert scalar['shared']['entry_programs'] == '3'
stubs = list(csv.DictReader((folder/'stubs.tsv').open(), delimiter='\t'))
assert {r['caller'] for r in stubs if r['callee']=='shared' and r['kind']=='compiled_import_stub'} == {'first', 'second'}
stub_ir = re.search(r'define [^\n]*@shared\([^}]+}', (folder/'stubs.ll').read_text()).group()
assert 'ret i64 0' in stub_ir and not re.search(r'\badd i64\b', stub_ir)
PY
echo LK_LINK_HOST_PASS
