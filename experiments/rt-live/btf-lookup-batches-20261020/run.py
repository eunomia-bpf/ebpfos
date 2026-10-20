#!/usr/bin/env python3
"""Exercise BTF batch admission and compare tracing-argument decisions."""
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
parser.add_argument('--expect-refusal',action='store_true',help='check the recorded atomic refusal while preserving the old bindings')
args = parser.parse_args()
w = args.work.resolve()
w.mkdir(parents=True, exist_ok=True)
r = args.out.resolve()
r.mkdir(parents=True, exist_ok=True)
s = Path('experiments/rt-live/btf-lookup-batches-20261020')
base = Path('.build/rt-credential-batches-20261020-01')

def run(label, a):
    a = list(map(str, a))
    p = subprocess.run(a, capture_output=True)
    (r / (label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=a, rc=p.returncode, stdout=p.stdout.decode(errors='replace'), stderr=p.stderr.decode(errors='replace'))).encode()))
    print(label, p.returncode, p.stdout.decode()[-700:], p.stderr.decode()[-1800:], flush=True)
    p.check_returncode()
run('context-driver-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-I','kernel/tools/lib','-I','kernel/tools/include',s/'contexts.c','.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'context-workload'])
raw=args.prepared.read_bytes()
catalog=json.loads(gzip.decompress(raw)if args.prepared.suffix=='.gz'else raw)
prepared = [v for v in catalog if v['status'] == 'emitted']
assert prepared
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
commands = [dict(op='link',functions=names[:2],require_all=True),dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-before.txt'),dict(op='link',functions=names[2:],require_all=True),dict(op='exec',argv=['/context-workload'],native_stdout='contexts.csv',stdout='/output/contexts-first.csv'),dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-after.txt'),dict(op='unlink',functions=names,require_all=True),dict(op='rollback'),dict(op='exec',argv=['/context-workload'],native_stdout='contexts.csv',stdout='/output/contexts-restored.csv'),dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-restored.txt'),dict(op='unlink',functions=names,require_all=True)]
(w/'commands.jsonl').write_text(''.join(json.dumps(v)+'\n'for v in commands))
plan=dict(image=str((base/'framework-image-final/arch/x86/boot/bzImage').resolve()),controller='controller',manager='manager.o',files={'controller':str(controller),'manager.o':str(manager),'context-workload':str(w/'context-workload'),'credential-workload':str((base/'credential-workload').resolve()),'sample-plan.json':str(w/'samples.json'),'sample-observer.o':str(Path('.build/rt-unicode-batches-20261020-01/batches/sample-observer.o').resolve())},sessions=[dict(catalog=str(w/'catalog.json'),commands=str(w/'commands.jsonl'),environment='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/sample-observer.o')],native='/credential-workload > /output/credentials.txt && /context-workload > /output/contexts.csv',compare=[dict(native='contexts.csv',compiled='contexts-'+phase+'.csv')for phase in ('first','restored')]+[dict(native='credentials.txt',compiled='credentials-'+phase+'.txt')for phase in ('before','after','restored')])
if args.expect_refusal:plan['sessions'][0]['expect']=[{},{},{'errno':-125}]
(w/'plan.json').write_text(json.dumps(plan,indent=2))
run('run',['python3','tools/rt.py','run','--plan',w/'plan.json','--work',w/args.tag,'--out',r/args.tag,'--guest-jobs','1'])
