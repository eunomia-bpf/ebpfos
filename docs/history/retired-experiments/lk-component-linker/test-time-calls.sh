#!/bin/sh
set -eu
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
build=$root/.build/lk-component-linker/time-test
mkdir -p "$build"
clang++ "$root/experiments/lk-component-linker/time-calls.cpp" \
  -o "$root/.build/lk-component-linker/time-calls" \
  $(llvm-config --cxxflags --ldflags --libs core irreader bitwriter) \
  -Wall -Wextra -Wno-unused-parameter
cat > "$build/input.c" <<'C'
__attribute__((noinline)) unsigned long long shared(unsigned long long *p, unsigned long long x) { return *p + x; }
__attribute__((noinline)) unsigned long long first(unsigned long long *p, unsigned long long x) { return shared(p, x) + 1; }
__attribute__((noinline)) unsigned long long second(unsigned long long *p, unsigned long long x) { return shared(p, x) + 2; }
C
python3 - "$root" "$build" <<'PY'
import sys
from pathlib import Path
root, build = map(Path, sys.argv[1:])
sys.path.insert(0, str(root/'experiments/lk-component-linker'))
from timing import collectors
source, records = collectors(['first','second'], 'shared')
(build/'collectors.c').write_text(source)
(build/'collectors.tsv').write_text(''.join(f"{r['owner']}\t{r['collector']}\n" for r in records))
PY
clang -O2 -g -emit-llvm -c "$build/input.c" -o "$build/input.bc"
clang -target bpf -O2 -g -emit-llvm -c "$build/collectors.c" -o "$build/collectors.bc"
llvm-link "$build/input.bc" "$build/collectors.bc" -o "$build/linked.bc"
"$root/.build/lk-component-linker/time-calls" --input "$build/linked.bc" \
  --target shared --collectors "$build/collectors.tsv" --out "$build/timed.bc"
llvm-dis "$build/linked.bc" -o "$build/before.ll"
llvm-dis "$build/timed.bc" -o "$build/after.ll"
if "$root/.build/lk-component-linker/time-calls" --input "$build/linked.bc" \
  --target absent --collectors "$build/collectors.tsv" --out "$build/invalid.bc" \
  > "$build/invalid.log" 2>&1; then
  echo 'absent call unexpectedly instrumented' >&2
  exit 1
fi
grep -q 'no matching source call sites' "$build/invalid.log"
python3 - "$build" <<'PY'
import re, sys
from pathlib import Path
root = Path(sys.argv[1])
before, after = [(root/name).read_text() for name in ('before.ll','after.ll')]
def body(text, name):
    value = re.search(r'^define [^\n]*@' + name + r'\([^\n]+\{\n(.*?)^}', text, re.M|re.S)[1]
    return re.sub(r'!\d+', '!metadata', value)
assert body(before, 'shared') == body(after, 'shared'), 'source callee body changed'
for name in ('first','second'):
    value = body(after, name)
    assert value.count('@shared(') == 1, 'source call replayed or deleted'
    assert value.count('inttoptr (i64 5 to ptr)') == 4, 'missing duration/control pair'
    assert value.count('@lk_collect_' + name + '(') == 1
    assert '@lk_collect_' not in body(before, name)
assert '@lk_ts0' in after and '@lk_ts1' in after, 'owner maps were shared'
print('LK_TIME_CALL_HOST_PASS original callee body, single existing call, four clocks, private collectors')
PY
