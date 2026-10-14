"""Load-only source-body diagnostic: a valid literal-NULL caller."""
from pathlib import Path
import gzip, importlib.util, json, subprocess

ROOT = Path('/workspaces/repository')
B = ROOT / '.build/u-guarded-object-inputs-20261014'
R = ROOT / 'results/u-guarded-object-inputs-20261014'
HERE = Path(__file__).resolve().parent
P = ROOT / '.build/wk-busybox-open-scope-20261014T144219Z'
for label, args in [
    ('build', ['clang++-18', '-O1', '-g0', '-std=c++17', '-I/usr/lib/llvm-18/include', HERE / 'null_caller.cpp', '-L/usr/lib/llvm-18/lib', '-lLLVM-18', '-o', B / 'null-caller']),
    ('prepare', [B / 'null-caller', B / '3134/after.bc', '__wk_btf_667265655f756964', B / 'null-caller.bc']),
    ('object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', B / 'null-caller.bc', '-o', B / 'null-caller.o'])]:
    args = list(map(str, args)); p = subprocess.run(args, capture_output=True)
    (R / ('null-caller-' + label + '.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args, rc=p.returncode)).encode() + b'\n' + p.stdout + p.stderr))
    p.check_returncode()
spec = importlib.util.spec_from_file_location('guest', ROOT / 'experiments/u-imports/atomic-retry-20261011.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.BUILD = B / 'guests'; m.RAW = R
outputs = m.guest('null-caller', ROOT / '.build/p-native-unused-bulk-20261014/image/arch/x86/boot/bzImage',
                  '/loader /null.o /output/null /null.fields > /output/null.load.log 2>&1',
                  [(P / 'loader', 'loader'), (B / 'null-caller.o', 'null.o'), (B / '3134/after.fields', 'null.fields')])
for name, data in outputs.items():
    (R / ('null-caller-' + name + '.gz')).write_bytes(gzip.compress(data))
