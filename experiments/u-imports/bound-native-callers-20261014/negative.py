"""NULL and scalar callers of both original roots; load only."""
from pathlib import Path
import subprocess, gzip, json, re, hashlib
ROOT = Path('/workspaces/repository')
B = ROOT / '.build/u-bound-native-callers-20261014'
R = ROOT / 'results/u-bound-native-callers-20261014'
rows = []
for i, name in [('6633', 'futex_exec_release'), ('6639', 'futex_exit_release')]:
    original = subprocess.check_output(['llvm-dis-18', str(B / i / 'after.bc'), '-o', '-']).decode()
    for label, number in [('null', 0), ('scalar', 7)]:
        identifier = i + '-' + label; d = B / identifier; d.mkdir(exist_ok=True)
        pattern = r'call ptr inttoptr \(i64 158 to ptr\)\(\)'
        source, count = re.subn(pattern, 'inttoptr i64 ' + str(number) + ' to ptr', original)
        assert count == 1
        (d / 'source.ll').write_text(source)
        for step, args in [('assemble', ['llvm-as-18', d / 'source.ll', '-o', d / 'after.bc']), ('object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', d / 'after.bc', '-o', d / 'after.o'])]:
            args = list(map(str, args)); p = subprocess.run(args, capture_output=True)
            (R / (identifier + '-' + step + '.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args, rc=p.returncode)).encode() + b'\n' + p.stdout + p.stderr))
            p.check_returncode()
        (d / 'after.fields').write_bytes((B / i / 'after.fields').read_bytes())
        rows.append(dict(id=identifier, function=name, arm='after', kind=label, object_sha256=hashlib.sha256((d / 'after.o').read_bytes()).hexdigest()))
(R / 'negative-objects.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
