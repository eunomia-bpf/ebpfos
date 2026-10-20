#!/usr/bin/env python3
"""Build an ordinary map system-call workload and run the prepared string helper through tools/rt.py."""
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
s = Path('experiments/rt-live/filter-batches-20261020')
base = Path('.build/rt-credential-batches-20261020-01')
sdk = Path('.build/rt-distinct-components-image-20261018-01/policy-selection/sdk/kernel')

def run(label, a):
    a = list(map(str, a))
    p = subprocess.run(a, capture_output=True)
    (r / (label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=a, rc=p.returncode, stdout=p.stdout.decode(errors='replace'), stderr=p.stderr.decode(errors='replace'))).encode()))
    print(label, p.returncode, p.stdout.decode()[-700:], p.stderr.decode()[-1800:], flush=True)
    p.check_returncode()
run('workload-build', ['clang-18', '-O2', '-g', '-Wall', '-Wextra', '-Werror', '-static', '-I', 'kernel/tools/lib', '-I', 'kernel/tools/include', s / 'storage.c', '.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a', '-lelf', '-lz', '-lzstd', '-o', w / 'storage-workload'])
run('filter-build', ['clang-18', '-O2', '-g', '-Wall', '-Wextra', '-Werror', '-static', s / 'filters.c', '-o', w / 'filter-workload'])
catalog = json.loads((args.prepared.resolve()).read_text())
prepared = [v for v in catalog if v['status'] == 'emitted']
assert len(prepared) == 1
getters = json.loads(Path('.build/rt-unicode-batches-20261020-01/credential-regression/functions.json').read_text())
getters = [v for v in getters if v['function'] in ['__x64_sys_getuid', '__x64_sys_geteuid']]
assert len(getters) == 2
catalog = getters + prepared
names = [v['function'] for v in catalog]
(w / 'catalog.json').write_text(json.dumps(catalog))
rt = w / 'runtime'
rr = r / 'runtime'
rt.mkdir(exist_ok=True)
rr.mkdir(exist_ok=True)
controller, manager = build_runtime([catalog], (base / 'runtime-inputs.json').resolve(), rt, rr)
samples = [dict(function=v['function'], slot=i, result_bits=v['site']['result_bits'], scalar_differential=False) for i, v in enumerate(catalog)]
(w / 'samples.json').write_text(json.dumps(samples))
commands = [dict(op='link', functions=names[:2], require_all=True), dict(op='exec', argv=['/credential-workload'], native_stdout='credentials.txt', stdout='/output/credentials-before.txt'), dict(op='link', functions=names[2:], require_all=True), dict(op='exec', argv=['/storage-workload'], native_stdout='maps.csv', stdout='/output/first.csv'), dict(op='exec', argv=['/filter-workload'], native_stdout='filters.csv', stdout='/output/filters-first.csv'), dict(op='exec', argv=['/credential-workload'], native_stdout='credentials.txt', stdout='/output/credentials-after.txt'), dict(op='unlink', functions=names, require_all=True), dict(op='rollback'), dict(op='exec', argv=['/storage-workload'], native_stdout='maps.csv', stdout='/output/restored.csv'), dict(op='exec', argv=['/filter-workload'], native_stdout='filters.csv', stdout='/output/filters-restored.csv'), dict(op='exec', argv=['/credential-workload'], native_stdout='credentials.txt', stdout='/output/credentials-restored.txt'), dict(op='unlink', functions=names, require_all=True)]
(w / 'commands.jsonl').write_text(''.join((json.dumps(v) + '\n' for v in commands)))
plan = dict(image=str((base / 'framework-image-final/arch/x86/boot/bzImage').resolve()), controller='controller', manager='manager.o', files={'controller': str(controller), 'manager.o': str(manager), 'storage-workload': str(w / 'storage-workload'), 'filter-workload': str(w / 'filter-workload'), 'credential-workload': str((base / 'credential-workload').resolve()), 'sample-plan.json': str(w / 'samples.json'), 'sample-observer.o': str(Path('.build/rt-unicode-batches-20261020-01/batches/sample-observer.o').resolve())}, sessions=[dict(catalog=str(w / 'catalog.json'), commands=str(w / 'commands.jsonl'), environment='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/sample-observer.o')], native='/credential-workload > /output/credentials.txt && /storage-workload > /output/maps.csv && /filter-workload > /output/filters.csv', compare=[dict(native='maps.csv', compiled='first.csv'), dict(native='maps.csv', compiled='restored.csv'), dict(native='filters.csv', compiled='filters-first.csv'), dict(native='filters.csv', compiled='filters-restored.csv')] + [dict(native='credentials.txt', compiled='credentials-'+phase+'.txt') for phase in ('before','after','restored')])
(w / 'plan.json').write_text(json.dumps(plan, indent=2))
run('run', ['python3', 'tools/rt.py', 'run', '--plan', w / 'plan.json', '--work', w / 'guest', '--out', r / 'guest', '--guest-jobs', '1'])
