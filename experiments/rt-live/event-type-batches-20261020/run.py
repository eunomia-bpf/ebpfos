#!/usr/bin/env python3
"""Publish event and type queries and compare ordinary Linux workloads."""
from pathlib import Path
import sys, subprocess, json, gzip
sys.path.insert(0, str(Path('.').resolve()))
from runtime.batch import build_runtime
import argparse
parser = argparse.ArgumentParser()
parser.add_argument('--work', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--prepared', type=Path, required=True)
parser.add_argument('--tag', default='guest-checked')
args = parser.parse_args()
w = args.work.resolve()
w.mkdir(parents=True, exist_ok=True)
r = args.out.resolve()
r.mkdir(parents=True, exist_ok=True)
s = Path('experiments/rt-live/event-type-batches-20261020')
base = Path('.build/rt-credential-batches-20261020-01')
sdk = Path('.build/rt-distinct-components-image-20261018-01/policy-selection/sdk/kernel')

def run(label, a):
    a = list(map(str, a))
    p = subprocess.run(a, capture_output=True)
    (r / (label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=a, rc=p.returncode, stdout=p.stdout.decode(errors='replace'), stderr=p.stderr.decode(errors='replace'))).encode()))
    print(label, p.returncode, p.stdout.decode()[-700:], p.stderr.decode()[-1800:], flush=True)
    p.check_returncode()
run('types-build',['clang++-18','-O2','-Wall','-Wextra','-Werror','-I','kernel/tools/lib','-I','kernel/tools/include',s/'types.cpp','.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'types'])
argv=[str(w/'types'),str((base/'framework-image-final/vmlinux').resolve())]
p=subprocess.run(argv,capture_output=True,text=True)
(r/'types-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode,stdout=p.stdout,stderr=p.stderr)).encode()))
p.check_returncode();(w/'types.h').write_text(p.stdout)
for wrong in [0,1]:
    run('typed-build-'+str(wrong),['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-funsigned-char','-DWRONG='+str(wrong),'-I',w,'-I',sdk/'include/uapi','-I',sdk/'tools/include','-I',sdk/'tools/lib','-I','/usr/include/x86_64-linux-gnu','-c',s/'typed.bpf.c','-o',w/('wrong.o'if wrong else'right.o')])
run('events-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static',s/'events.c','-o',w/'events-workload'])
run('typed-driver-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-I','kernel/tools/lib','-I','kernel/tools/include',s/'typed.c','.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'typed-workload'])
catalog = json.loads((args.prepared.resolve()).read_text())
prepared = [v for v in catalog if v['status'] == 'emitted']
assert len(prepared) == 2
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
commands = [dict(op='link', functions=names[:2], require_all=True), dict(op='exec', argv=['/credential-workload'], native_stdout='credentials.txt', stdout='/output/credentials-before.txt'), dict(op='link', functions=names[2:], require_all=True), dict(op='exec', argv=['/events-workload'], native_stdout='events.csv', stdout='/output/events-first.csv'), dict(op='exec', argv=['/typed-workload'], native_stdout='typed.csv', stdout='/output/typed-first.csv'), dict(op='exec', argv=['/credential-workload'], native_stdout='credentials.txt', stdout='/output/credentials-after.txt'), dict(op='unlink', functions=names, require_all=True), dict(op='rollback'), dict(op='exec', argv=['/events-workload'], native_stdout='events.csv', stdout='/output/events-restored.csv'), dict(op='exec', argv=['/typed-workload'], native_stdout='typed.csv', stdout='/output/typed-restored.csv'), dict(op='exec', argv=['/credential-workload'], native_stdout='credentials.txt', stdout='/output/credentials-restored.txt'), dict(op='unlink', functions=names, require_all=True)]
(w / 'commands.jsonl').write_text(''.join((json.dumps(v) + '\n' for v in commands)))
plan = dict(image=str((base / 'framework-image-final/arch/x86/boot/bzImage').resolve()), controller='controller', manager='manager.o', files={'controller': str(controller), 'manager.o': str(manager), 'events-workload': str(w / 'events-workload'), 'typed-workload': str(w/'typed-workload'), 'right.o': str(w/'right.o'), 'wrong.o': str(w/'wrong.o'), 'credential-workload': str((base / 'credential-workload').resolve()), 'sample-plan.json': str(w / 'samples.json'), 'sample-observer.o': str(Path('.build/rt-unicode-batches-20261020-01/batches/sample-observer.o').resolve())}, sessions=[dict(catalog=str(w / 'catalog.json'), commands=str(w / 'commands.jsonl'), environment='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/sample-observer.o')], native='/credential-workload > /output/credentials.txt && /events-workload > /output/events.csv && /typed-workload > /output/typed.csv', compare=[dict(native=k+'.csv',compiled=k+'-'+phase+'.csv')for k in ['events','typed']for phase in ['first','restored']] + [dict(native='credentials.txt', compiled='credentials-'+phase+'.txt') for phase in ('before','after','restored')])
(w / 'plan.json').write_text(json.dumps(plan, indent=2))
run('run', ['python3', 'tools/rt.py', 'run', '--plan', w / 'plan.json', '--work', w / args.tag, '--out', r / args.tag, '--guest-jobs', '1'])
