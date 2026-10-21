#!/usr/bin/env python3
"""Publish newly admitted address-packet initializers."""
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
s = Path('experiments/rt-live/map-accounting-batches-20261021')
base = Path('.build/rt-credential-batches-20261020-01')

def run(label, a):
    a = list(map(str, a))
    p = subprocess.run(a, capture_output=True)
    (r / (label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=a, rc=p.returncode, stdout=p.stdout.decode(errors='replace'), stderr=p.stderr.decode(errors='replace'))).encode()))
    print(label, p.returncode, p.stdout.decode()[-700:], p.stderr.decode()[-1800:], flush=True)
    p.check_returncode()
run('map-driver-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-I','kernel/tools/lib','-I','kernel/tools/include','-I','.build/rt-credential-framework-image-20261020-01/source/tools/include/uapi',s/'maps.c','.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'map-workload'])
run('query-build',['clang-18','-O2','-g','-target','bpf','-D__TARGET_ARCH_x86','-I','kernel/tools/lib','-I','.build/rt-credential-framework-image-20261020-01/source/tools/include/uapi','-I','/usr/include/x86_64-linux-gnu','-c',s/'query.bpf.c','-o',w/'query.o'])
run('query-driver-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-I','kernel/tools/lib','-I','kernel/tools/include','-I','.build/rt-credential-framework-image-20261020-01/source/tools/include/uapi',s/'queries.c','.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'query-workload'])
raw=args.prepared.read_bytes()
catalog=json.loads(gzip.decompress(raw)if args.prepared.suffix=='.gz'else raw)
prepared = [v for v in catalog if v['status'] == 'emitted']
assert len(prepared)==3
scheduler=json.loads(gzip.decompress(Path('results/rt-scheduler-state-batches-20261021-01/prepare/functions.json.gz').read_bytes()))
prepared += [v for v in scheduler if v['status']=='emitted']
assert len(prepared)==7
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
commands = [dict(op='link',functions=names[:2],require_all=True),dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-before.txt'),dict(op='link',functions=names[2:],require_all=True),dict(op='exec',argv=['/map-workload'],native_stdout='maps.csv',stdout='/output/maps-first.csv'),dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-after.txt'),dict(op='unlink',functions=names,require_all=True),dict(op='rollback'),dict(op='exec',argv=['/map-workload'],native_stdout='maps.csv',stdout='/output/maps-restored.csv'),dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-restored.txt'),dict(op='unlink',functions=names,require_all=True)]
commands.insert(4,dict(op='exec',argv=['/query-workload'],native_stdout='queries.csv',stdout='/output/queries-first.csv'))
commands.insert(9,dict(op='exec',argv=['/query-workload'],native_stdout='queries.csv',stdout='/output/queries-restored.csv'))
commands[2]['functions']=['bpf_dynptr_init','bpf_image_ksym_init','insn_init']
# Keep a resident entry in the request while adding the scheduler batch.
followup=['bpf_image_ksym_init']+[v['function']for v in scheduler if v['status']=='emitted']
commands.insert(3,dict(op='link',functions=followup,require_all=True))
(w/'commands.jsonl').write_text(''.join(json.dumps(v)+'\n'for v in commands))
plan=dict(image=str((base/'framework-image-final/arch/x86/boot/bzImage').resolve()),controller='controller',manager='manager.o',files={'controller':str(controller),'manager.o':str(manager),'map-workload':str(w/'map-workload'),'query-workload':str(w/'query-workload'),'query.o':str(w/'query.o'),'credential-workload':str((base/'credential-workload').resolve()),'sample-plan.json':str(w/'samples.json'),'sample-observer.o':str(Path('.build/rt-unicode-batches-20261020-01/batches/sample-observer.o').resolve())},sessions=[dict(catalog=str(w/'catalog.json'),commands=str(w/'commands.jsonl'),environment='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/sample-observer.o')],native='/credential-workload > /output/credentials.txt && /map-workload > /output/maps.csv && /query-workload > /output/queries.csv',compare=[dict(native='maps.csv',compiled='maps-'+phase+'.csv')for phase in ('first','restored')]+[dict(native='credentials.txt',compiled='credentials-'+phase+'.txt')for phase in ('before','after','restored')])
plan['compare'] += [dict(native='queries.csv',compiled='queries-'+phase+'.csv')for phase in ('first','restored')]
(w/'plan.json').write_text(json.dumps(plan,indent=2))
run('run',['python3','tools/rt.py','run','--plan',w/'plan.json','--work',w/args.tag,'--out',r/args.tag,'--guest-jobs','1'])
