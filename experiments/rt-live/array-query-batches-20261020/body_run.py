#!/usr/bin/env python3
"""Build BTF name and extent callers and run the prepared queries through tools/rt.py."""
from pathlib import Path
import sys, subprocess, json, gzip
sys.path.insert(0, str(Path('.').resolve()))
from runtime.batch import build_runtime
import argparse
parser = argparse.ArgumentParser()
parser.add_argument('--work', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--prepared', type=Path, required=True)
parser.add_argument('--tag', default='guest-body-replay')
args = parser.parse_args()
w = args.work.resolve()
w.mkdir(parents=True, exist_ok=True)
r = args.out.resolve()
r.mkdir(parents=True, exist_ok=True)
s = Path('experiments/rt-live/array-query-batches-20261020')
base = Path('.build/rt-credential-batches-20261020-01')
sdk = Path('.build/rt-distinct-components-image-20261018-01/policy-selection/sdk/kernel')

def run(label, a):
    a = list(map(str, a))
    p = subprocess.run(a, capture_output=True)
    (r / (label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=a, rc=p.returncode, stdout=p.stdout.decode(errors='replace'), stderr=p.stderr.decode(errors='replace'))).encode()))
    print(label, p.returncode, p.stdout.decode()[-700:], p.stderr.decode()[-1800:], flush=True)
    p.check_returncode()
run('queries-build', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', '-I', sdk / 'include/uapi', '-I', sdk / 'tools/include', '-I', sdk / 'tools/lib', '-I', '/usr/include/x86_64-linux-gnu', '-c', s / 'queries.bpf.c', '-o', w / 'queries.o'])
run('workload-build', ['clang-18', '-O2', '-g', '-Wall', '-Wextra', '-Werror', '-static', '-I', 'kernel/tools/lib', '-I', 'kernel/tools/include', s / 'workload.c', '.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a', '-lelf', '-lz', '-lzstd', '-o', w / 'queries-workload'])
catalog = json.loads((args.prepared.resolve()).read_text())
prepared = [v for v in catalog if v['status'] == 'emitted']
assert len(prepared) == 2
# The ordinary Linux callers are inlined in this L1. This separate check
# executes the prepared bodies without counting it as a published entry call.
shape_tool=w/'btf-order'
headers=[]
for label,image in [('target','.build/rt-credential-batches-20261020-01/framework-image-final/vmlinux'),('native','/var/tmp/sc-native-inline-cr4-20261012/image/vmlinux')]:
    q=subprocess.run([str(shape_tool),image,'--definition'],capture_output=True,text=True)
    (r/(label+'-shape-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=[str(shape_tool),image,'--definition'],rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()))
    q.check_returncode();headers.append(q.stdout)
assert headers[0]==headers[1]
(w/'definition.h').write_text(headers[0])
run('body-build',['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-fshort-wchar','-funsigned-char','-I',w,'-I',sdk/'include/uapi','-I',sdk/'tools/include','-I',sdk/'tools/lib','-I','/usr/include/x86_64-linux-gnu','-emit-llvm','-c',s/'body.bpf.c','-o',w/'body.bc'])
units=[]
for row in [v for v in prepared if v['function']=='btf_nr_types']:
    unit=w/(row['function']+'.bc');units.append(unit)
    run('extract-'+row['function'],['llvm-extract-18','--func='+row['function'],'--recursive',Path(row['object']).with_name('component-final.bc'),'-o',unit])
run('body-join',['.build/rt-pid-provider-batches-20261020-01/runtime-tools/compiled-imports','--source-closure',w/'body.bc',w/'body-linked.bc',*units])
run('body-codegen',['llc-18','-march=bpf','-mcpu=v3','-filetype=obj',w/'body-linked.bc','-o',w/'body.o'])
run('native-body-extract',['llvm-extract-18','--func=btf_nr_types','--recursive','/var/tmp/sc-native-inline-cr4-20261012/image/kernel/bpf/btf.o','-o',w/'native-body.bc'])
run('native-body-object',['clang-18','-O2','-c',w/'native-body.bc','-o',w/'native-body.o'])
run('native-body-wrapper',['clang-18','-O2','-g','-funsigned-char','-I',w,'-c',s/'body-native.c','-o',w/'native-wrapper.o'])
run('body-driver-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-I',w,'-I','kernel/tools/lib','-I','kernel/tools/include',s/'body.c',w/'native-wrapper.o',w/'native-body.o','.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'body-test'])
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
commands = [dict(op='link', functions=names[:2], require_all=True), dict(op='exec', argv=['/credential-workload'], native_stdout='credentials.txt', stdout='/output/credentials-before.txt'), dict(op='link', functions=names[2:], require_all=True), dict(op='exec', argv=['/queries-workload'], native_stdout='queries.csv', stdout='/output/first.csv'), dict(op='exec', argv=['/body-test','bpf'], native_stdout='body.csv', stdout='/output/body-first.csv'), dict(op='exec', argv=['/credential-workload'], native_stdout='credentials.txt', stdout='/output/credentials-after.txt'), dict(op='unlink', functions=names, require_all=True), dict(op='rollback'), dict(op='exec', argv=['/queries-workload'], native_stdout='queries.csv', stdout='/output/restored.csv'), dict(op='exec', argv=['/body-test','bpf'], native_stdout='body.csv', stdout='/output/body-restored.csv'), dict(op='exec', argv=['/credential-workload'], native_stdout='credentials.txt', stdout='/output/credentials-restored.txt'), dict(op='unlink', functions=names, require_all=True)]
(w / 'commands.jsonl').write_text(''.join((json.dumps(v) + '\n' for v in commands)))
plan = dict(image=str((base / 'framework-image-final/arch/x86/boot/bzImage').resolve()), controller='controller', manager='manager.o', files={'controller': str(controller), 'manager.o': str(manager), 'queries-workload': str(w / 'queries-workload'), 'credential-workload': str((base / 'credential-workload').resolve()), 'queries.o': str(w / 'queries.o'), 'body.o': str(w/'body.o'), 'body-test': str(w/'body-test'), 'sample-plan.json': str(w / 'samples.json'), 'sample-observer.o': str(Path('.build/rt-unicode-batches-20261020-01/batches/sample-observer.o').resolve())}, sessions=[dict(catalog=str(w / 'catalog.json'), commands=str(w / 'commands.jsonl'), environment='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/sample-observer.o')], native='/credential-workload > /output/credentials.txt && /queries-workload > /output/queries.csv && /body-test native > /output/body.csv', compare=[dict(native='queries.csv', compiled='first.csv'), dict(native='queries.csv', compiled='restored.csv'), dict(native='body.csv',compiled='body-first.csv'), dict(native='body.csv',compiled='body-restored.csv')] + [dict(native='credentials.txt', compiled='credentials-'+phase+'.txt') for phase in ('before','after','restored')])
(w / 'plan.json').write_text(json.dumps(plan, indent=2))
run('run', ['python3', 'tools/rt.py', 'run', '--plan', w / 'plan.json', '--work', w / args.tag, '--out', r / args.tag, '--guest-jobs', '1'])
