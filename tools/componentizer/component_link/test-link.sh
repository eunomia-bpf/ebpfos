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
cat > "$build/entry-census.c" <<'C'
static __attribute__((noinline)) unsigned long shared(unsigned long x) { return x + 7; }
static __attribute__((noinline)) unsigned long callback(unsigned long x) { return x + 3; }
static __attribute__((noinline)) unsigned long outside_target(unsigned long x) { return x + 5; }
unsigned long (*registered_callback)(unsigned long) = callback;
unsigned long first(unsigned long x) { return shared(x) + 1; }
unsigned long second(unsigned long x) { return shared(x) + 2; }
unsigned long outside(unsigned long x) { return outside_target(x); }
C
clang -O2 -g -emit-llvm -c "$build/entry-census.c" -o "$build/entry-census.bc"
printf '%s\n' first second shared callback outside_target > "$build/census-members.txt"
"$build/link" --input "$build/entry-census.bc" --members "$build/census-members.txt" \
  --out "$build/unused.bc" --graph "$build/unused.tsv" --inventory "$build/entry-census.tsv"
clang -O2 -emit-llvm -c "$build/input.c" -o "$build/untyped.bc"
if "$build/link" --input "$build/untyped.bc" --members "$build/members.txt" \
  --scalar-diagnostic --out "$build/untyped-out.bc" --graph "$build/untyped.tsv" \
  > "$build/untyped.log" 2>&1; then
  echo 'untyped members unexpectedly accepted' >&2
  exit 1
fi
grep -q 'member lacks BTF source signature:' "$build/untyped.log"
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
printf 'shared\tbpf_component_shared\n' > "$build/component-imports.tsv"
"$build/link" --input "$build/input.bc" --members "$build/import-members.txt" \
  --scalar-diagnostic --component-imports "$build/component-imports.tsv" \
  --out "$build/component-import.bc" --graph "$build/component-import.tsv"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$build/component-import.bc" -o "$build/component-import.o"
llvm-dis "$build/component-import.bc" -o "$build/component-import.ll"
llvm-objdump -dr "$build/component-import.o" > "$build/component-import.txt"
if "$build/link" --input "$build/input.bc" --members "$build/members.txt" \
  --component-imports "$build/component-imports.tsv" --out "$build/invalid-import.bc" \
  --graph "$build/invalid-import.tsv" > "$build/invalid-import.log" 2>&1; then
  echo 'component member unexpectedly accepted as an import' >&2
  exit 1
fi
grep -q 'invalid component import: shared' "$build/invalid-import.log"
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
census = {r['function']: r for r in csv.DictReader((folder/'entry-census.tsv').open(), delimiter='\t')}
exports = {name for name, r in census.items() if r['external_linkage']=='1' or
           r['address_taken']=='1' or r['outside_callers'] or not r['inside_callers']}
assert exports == {'first', 'second', 'callback', 'outside_target'}
assert census['shared']['inside_callers'] == 'first,second'
assert census['outside_target']['outside_callers'] == 'outside'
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
component_import = (folder/'component-import.ll').read_text()
assert re.search(r'^declare .*@bpf_component_shared\(.*section "\.ksyms"', component_import, re.M)
declaration = next(line for line in component_import.splitlines() if line.startswith('declare ') and '@bpf_component_shared(' in line)
attribute_group = re.search(r'#(\d+)', declaration)
if attribute_group:
    attributes = re.search(r'^attributes #' + attribute_group[1] + r' = (.*)$', component_import, re.M)[1]
    assert not re.search(r'\b(?:memory\(|nosync|nofree|speculatable)', attributes)
assert not re.search(r'^define .*@shared\(', component_import, re.M)
assert (folder/'component-import.txt').read_text().count('R_BPF_64_32\tbpf_component_shared') == 2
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
