#!/bin/sh
set -eu
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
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
grep -q 'incompatible compiled call ABI' "$out/bad.log"
echo "S_LINK_HOST_PASS $out"
# Importing s_mix introduces s_leaf from an earlier provider. LLVM's
# one-pass OnlyNeeded linking alone would leave that declaration unresolved.
cat > "$out/middle.c" <<'C'
extern unsigned long long s_leaf(unsigned long long);
__attribute__((noinline)) unsigned long long s_mix(unsigned long long x)
{
    return s_leaf(x);
}
C
clang -target bpf -O2 -g -emit-llvm -c "$out/middle.c" -o "$out/middle.bc"
clang -target bpf -O2 -g -Ds_mix=s_leaf -emit-llvm -c "$root/experiments/s-composed-perf/callee.c" -o "$out/leaf.bc"
"$out/link" --root "$out/caller.bc" --provider "$out/leaf.bc" --provider "$out/middle.bc" \
  --out "$out/transitive.bc" --graph "$out/transitive.tsv" 2> "$out/transitive.log"
python3 - "$out" <<'PY'
import csv, sys
from pathlib import Path
rows = list(csv.DictReader((Path(sys.argv[1])/'transitive.tsv').open(), delimiter='\t'))
assert {'caller': 's_mix', 'callee': 's_leaf', 'kind': 'compiled_direct'} in rows
assert not any(r['kind']=='import_boundary' for r in rows)
PY
if "$out/link" --root "$out/caller.bc" --provider "$out/callee.bc" --provider "$out/middle.bc" \
  --out "$out/ambiguous.bc" --graph "$out/ambiguous.tsv" 2> "$out/ambiguous.log"; then
  echo 'Ambiguous compiled definition unexpectedly linked' >&2
  exit 1
fi
grep -q 'ambiguous compiled definition' "$out/ambiguous.log"
echo "S_TRANSITIVE_HOST_PASS $out"
# One provider can satisfy several declarations in a single LinkOnlyNeeded
# operation. The second declaration must receive the same ABI validation.
cat > "$out/collision-root.c" <<'C'
extern unsigned long long s_mix(unsigned long long);
extern unsigned s_leaf(unsigned);
__attribute__((section("syscall"))) int s_collision(unsigned long long *ctx)
{
    return s_mix(*ctx) + s_leaf(*ctx);
}
C
cat > "$out/collision-provider.c" <<'C'
unsigned long long s_mix(unsigned long long x) { return x + 1; }
unsigned long long s_leaf(unsigned long long x) { return x + 2; }
C
clang -target bpf -O2 -emit-llvm -c "$out/collision-root.c" -o "$out/collision-root.bc"
clang -target bpf -O2 -emit-llvm -c "$out/collision-provider.c" -o "$out/collision-provider.bc"
if "$out/link" --root "$out/collision-root.bc" --provider "$out/collision-provider.bc" \
  --out "$out/collision.bc" --graph "$out/collision.tsv" 2> "$out/collision.log"; then
  echo 'Secondary ABI mismatch unexpectedly linked' >&2
  exit 1
fi
grep -q 'incompatible compiled call ABI: s_leaf' "$out/collision.log"
echo "S_MULTI_IMPORT_HOST_PASS $out"
