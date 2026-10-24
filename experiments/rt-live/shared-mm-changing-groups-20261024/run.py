#!/usr/bin/env python3
"""Run changing credentials and shared-mask effects under two process versions."""
import argparse
import gzip
import json
import subprocess
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--work', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
w, r = a.work.resolve(), a.out.resolve()
w.mkdir(parents=True, exist_ok=True)
r.mkdir(parents=True, exist_ok=True)
here = Path(__file__).resolve().parent

def value(path):
    return json.loads(gzip.decompress(Path(path).read_bytes()))

def run(label, argv):
    argv = list(map(str, argv))
    q = subprocess.run(argv, capture_output=True, text=True)
    (r / (label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(
        dict(argv=argv, rc=q.returncode, stdout=q.stdout, stderr=q.stderr)).encode()))
    print(label, q.returncode, q.stdout[-800:], q.stderr[-1200:], flush=True)
    q.check_returncode()

base = value('results/rt-shared-mm-distinct-versions-20261023-01/frozen-retire/plan.json.gz')
run('selection-build', ['clang-18', '-O2', '-g', '-Wall', '-Wextra', '-Werror',
    '-static', '-pthread', '-Ikernel/tools/include/uapi', '-Ikernel/tools/include', '-Ikernel/tools/lib',
    here / 'selection.c', Path('.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve(),
    '-lelf', '-lz', '-lzstd', '-o', w / 'selection'])
run('compiler-identity', ['clang-18', '--version'])
versions = value('results/rt-group-query-common-compiler-20261022-01/functions.json.gz')
peers = [v for v in value('results/rt-directory-position-state-batch-process-20261022-01/functions.json.gz')
         if v['function'] in ['__x64_sys_umask', '__x64_sys_personality']]
assert len(peers) == 2
catalogs = {}
for label in ['three', 'four']:
    path = w / (label + '-catalog.json')
    path.write_text(json.dumps([versions[label], *peers]))
    catalogs[label] = path
blocked = value('results/rt-credential-intake-batches-20261023-01/intake/prepared.json.gz')
assert len(blocked) == 2 and all(v['status'] == 'native' for v in blocked)
mixed = w / 'mixed-catalog.json'
mixed.write_text(json.dumps([versions['four'], *peers, *blocked]))
names = ['__x64_sys_getgroups', '__x64_sys_umask', '__x64_sys_personality']
commands = [
    dict(op='status', lifetimes=True),
    dict(op='link', functions=names, require_all=True),
    dict(op='link', functions=names + [v['function'] for v in blocked],
         catalog=str(mixed), require_all=True, expect_errno=-125),
    dict(op='status', lifetimes=True),
    dict(op='link', functions=names, catalog=str(catalogs['four']), require_all=True),
    dict(op='exec', argv=['/selection'], inherit_views=[1, 2],
         stdout='/output/shared-selection.csv', native_stdout='shared-selection.csv'),
    dict(op='unlink', functions=names, require_all=True),
    dict(op='rollback'),
    dict(op='status', lifetimes=True),
    dict(op='unlink', functions=names, require_all=True),
    dict(op='commit'),
    dict(op='retire', functions=names),
    dict(op='status', lifetimes=True, lifetime_wait_ms=5000),
]
path = w / 'commands.jsonl'
path.write_text(''.join(json.dumps(v) + '\n' for v in commands))
sample = w / 'sample.json'
sample.write_text(json.dumps([dict(function=n, slot=i, result_bits=64, scalar_differential=False)
                             for i, n in enumerate(names)]))
saved = Path('/var/tmp/rt-shared-mm-offer-retirement-20261023-01/write-only-keep-task-guests/compiled-guest/fs')
files = {n: str(saved / n) for n in ['manager.o', 'task-manager.o', 'observer.o']}
files['controller'] = base['files']['controller']
files.update(selection=str(w / 'selection'), **{'sample.json': str(sample)})
plan = dict(image=base['image'], controller='controller', manager='manager.o',
    task_manager='task-manager.o', files=files,
    sessions=[dict(scope='task', catalog=str(catalogs['three']), commands=str(path),
                   environment='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o')],
    native='/selection > /output/shared-selection.csv',
    compare=[dict(native='shared-selection.csv', compiled='shared-selection.csv')],
    timeout_seconds=240)
path = w / 'plan.json'
path.write_text(json.dumps(plan, indent=2))
run('matched', ['python3', 'tools/rt.py', 'run', '--plan', path,
               '--work', w / 'guests', '--out', r / 'matched', '--guest-jobs', '1'])
