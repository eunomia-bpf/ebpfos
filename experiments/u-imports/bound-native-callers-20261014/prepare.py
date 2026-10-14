"""Combine literal native names with typed callers on eleven saved WK roots."""
from pathlib import Path
import gzip, json, subprocess, os, hashlib, sys
ROOT = Path('/workspaces/repository')
B = ROOT / '.build/u-bound-native-callers-20261014'
R = ROOT / 'results/u-bound-native-callers-20261014'
P = ROOT / '.build/wk-busybox-open-scope-20261014T125904Z'
V = ROOT / '.build/v-typed-entry-group-20261014'
IMAGE = ROOT / '.build/p-formatted-bindings-20261014/image'
sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))
from verdict_protocol import btf_strings
rows = json.loads((B / 'rows.json').read_text())
assert len(rows) == 11
records = []
def run(i, label, argv):
    argv = list(map(str, argv))
    p = subprocess.run(argv, capture_output=True, env={**os.environ, 'EBPFOS_TYPE_BTF': str(IMAGE / 'vmlinux')})
    (R / (str(i) + '-' + label + '.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv, rc=p.returncode)).encode() + b'\n' + p.stdout + p.stderr))
    p.check_returncode()
    return p.stdout
for row in rows:
    i = row['id']; d = B / str(i)
    names = [s.split('\t')[0] for s in run(i, 'names', [P / 'driver', '--input', d / 'source.bc', '--out', '/dev/null', '--source-names']).decode().splitlines()]
    pair = []
    for arm, driver in [('before', V / 'driver-baseline'), ('after', V / 'driver')]:
        run(i, arm + '-driver', [driver, '--input', d / 'source.bc', '--entry', row['function'], '--btf', IMAGE / 'vmlinux', '--out', d / (arm + '-driver.bc')])
        run(i, arm + '-same-bodies', ['llvm-diff-18', d / 'source.bc', d / (arm + '-driver.bc'), *names])
        run(i, arm + '-names', ['opt-18', '-load-pass-plugin=' + str(ROOT / '.build/u-literal-native-imports-20261014/after.so'), '-passes=ebpfos-component-subprograms,verify', d / (arm + '-driver.bc'), '-o', d / (arm + '.bc')])
        run(i, arm + '-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', d / (arm + '.bc'), '-o', d / (arm + '.o')])
        run(i, arm + '-fields', [P / 'field-tool', '--input', d / (arm + '.bc'), '--btf', IMAGE / 'vmlinux', '--table', d / (arm + '.scalar'), '--load-table', d / (arm + '.source.fields'), '--report', d / (arm + '.sites')])
        present = btf_strings((d / (arm + '.o')).read_bytes()); header = b'function\tbtf_id\toffset\tsize\n'
        fields = {s for s in (d / (arm + '.source.fields')).read_bytes().splitlines() if s and s != header.strip() and (s.split()[0] in present or b'__wk_btf_' + s.split()[0].hex().encode() in present)}
        (d / (arm + '.fields')).write_bytes(header + b''.join(s + b'\n' for s in sorted(fields)))
        ir = run(i, arm + '-ir', ['llvm-dis-18', d / (arm + '.bc'), '-o', '-']).decode()
        pair.append(dict(id=i, function=row['function'], arm=arm, typed_producer='i64 158 to ptr' in ir, object_sha256=hashlib.sha256((d / (arm + '.o')).read_bytes()).hexdigest()))
    assert (d / 'before.fields').read_bytes() == (d / 'after.fields').read_bytes(), row['function']
    print(row['function'], [x['typed_producer'] for x in pair], flush=True)
    records.extend(pair)
(R / 'objects.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()))
