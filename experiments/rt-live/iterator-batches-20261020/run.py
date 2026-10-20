#!/usr/bin/env python3
"""Build an ordinary BPF caller and run the prepared iterator entries through tools/rt.py."""
from pathlib import Path
import sys, subprocess, json, gzip
sys.path.insert(0, str(Path('.').resolve()))
from runtime.batch import build_runtime
import argparse
parser = argparse.ArgumentParser()
parser.add_argument('--work', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--prepared', type=Path, required=True)
args = parser.parse_args()
w = args.work.resolve()
w.mkdir(parents=True, exist_ok=True)
r = args.out.resolve()
r.mkdir(parents=True, exist_ok=True)
s = Path('experiments/rt-live/iterator-batches-20261020')
base = Path('.build/rt-credential-batches-20261020-01')
sdk = Path('.build/rt-distinct-components-image-20261018-01/policy-selection/sdk/kernel')

def run(label, a):
    a = list(map(str, a))
    p = subprocess.run(a, capture_output=True)
    (r / (label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=a, rc=p.returncode, stdout=p.stdout.decode(errors='replace'), stderr=p.stderr.decode(errors='replace'))).encode()))
    print(label, p.returncode, p.stdout.decode()[-700:], p.stderr.decode()[-1800:], flush=True)
    p.check_returncode()
run('iterator-build', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', '-I', sdk / 'include/uapi', '-I', sdk / 'tools/include', '-I', sdk / 'tools/lib', '-I', '/usr/include/x86_64-linux-gnu', '-c', s / 'iterator.bpf.c', '-o', w / 'iterator.o'])
run('workload-build', ['clang-18', '-O2', '-g', '-Wall', '-Wextra', '-Werror', '-static', '-I', 'kernel/tools/lib', '-I', 'kernel/tools/include', s / 'workload.c', '.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a', '-lelf', '-lz', '-lzstd', '-o', w / 'iterator-workload'])
catalog = json.loads((args.prepared.resolve()).read_text())
prepared = [v for v in catalog if v['status'] == 'emitted']
names = [v['function'] for v in prepared]
assert len(prepared) == 2
rt = w / 'runtime'
rr = r / 'runtime'
rt.mkdir(exist_ok=True)
rr.mkdir(exist_ok=True)
controller, manager = build_runtime([catalog], (base / 'runtime-inputs.json').resolve(), rt, rr)
samples = [dict(function=v['function'], slot=i, result_bits=v['site']['result_bits'], scalar_differential=False) for i, v in enumerate(prepared)]
(w / 'samples.json').write_text(json.dumps(samples))
commands = [dict(op='link', functions=names[:1], require_all=True), dict(op='link', functions=names[1:], require_all=True), dict(op='exec', argv=['/iterator-workload'], native_stdout='iterator.csv', stdout='/output/first.csv'), dict(op='unlink', functions=names, require_all=True), dict(op='rollback'), dict(op='exec', argv=['/iterator-workload'], native_stdout='iterator.csv', stdout='/output/restored.csv'), dict(op='unlink', functions=names, require_all=True)]
(w / 'commands.jsonl').write_text(''.join((json.dumps(v) + '\n' for v in commands)))
plan = dict(image=str((base / 'framework-image-final/arch/x86/boot/bzImage').resolve()), controller='controller', manager='manager.o', files={'controller': str(controller), 'manager.o': str(manager), 'iterator-workload': str(w / 'iterator-workload'), 'iterator.o': str(w / 'iterator.o'), 'sample-plan.json': str(w / 'samples.json'), 'sample-observer.o': str(Path('.build/rt-unicode-batches-20261020-01/batches/sample-observer.o').resolve())}, sessions=[dict(catalog=str(args.prepared.resolve()), commands=str(w / 'commands.jsonl'), environment='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/sample-observer.o')], native='/iterator-workload > /output/iterator.csv', compare=[dict(native='iterator.csv', compiled='first.csv'), dict(native='iterator.csv', compiled='restored.csv')])
(w / 'plan.json').write_text(json.dumps(plan, indent=2))
run('run', ['python3', 'tools/rt.py', 'run', '--plan', w / 'plan.json', '--work', w / 'guest', '--out', r / 'guest', '--guest-jobs', '1'])
