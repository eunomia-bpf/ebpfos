#!/usr/bin/env python3
"""Publish integer parsing export and internal members."""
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
s = Path('experiments/rt-live/integer-parsing-batches-20261021')
base = Path('.build/rt-credential-batches-20261020-01')

def run(label, a):
    a = list(map(str, a))
    p = subprocess.run(a, capture_output=True)
    (r / (label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=a, rc=p.returncode, stdout=p.stdout.decode(errors='replace'), stderr=p.stderr.decode(errors='replace'))).encode()))
    print(label, p.returncode, p.stdout.decode()[-700:], p.stderr.decode()[-1800:], flush=True)
    p.check_returncode()
run('map-driver-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-I','kernel/tools/lib','-I','kernel/tools/include','-I','.build/rt-credential-framework-image-20261020-01/source/tools/include/uapi',Path('experiments/rt-live/process-init-batches-20261021/processes.c'),'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-lm','-o',w/'map-workload'])
run('console-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static',s/'console.c','-o',w/'console'])
raw=args.prepared.read_bytes()
catalog=json.loads(gzip.decompress(raw)if args.prepared.suffix=='.gz'else raw)
members = [v for v in catalog if v['status']=='compiled']
assert len(catalog)==len(members)==7
boundaries={}
for phase in ['wave-final',*[f'wave-{i}'for i in range(1,len(members)+1)]]:
 path=args.prepared.parent/phase/'functions.json.gz'
 if path.exists():
  for row in json.loads(gzip.decompress(path.read_bytes())):
   if row.get('reason','').startswith('native-entry:'):boundaries[row['function']]=row
prepared=[boundaries[v['function']]for v in members]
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
build=json.loads(gzip.decompress((rr/'runtime-build/controller.log.gz').read_bytes()).split(b'\n',1)[0])['argv']
source=next(i for i,x in enumerate(build)if x.endswith('/ondemand_switch.cpp'));build[source]=str((s/'admission.cpp').resolve());build[-1]=str(w/'library-admission');run('admission-build',build)
member_files={};member_catalog=[]
for i,v in enumerate(members):
 for key,suffix in [('object','.o'),('fields','.tsv')]:member_files[f'member{i}'+suffix]=str(Path(v[key]).resolve())
 member_catalog.append(dict(function=v['function'],object=f'/member{i}.o',fields=f'/member{i}.tsv'))
(w/'members.json').write_text(json.dumps(member_catalog))
samples = [dict(function=v['function'], slot=i, result_bits=v['site']['result_bits'], scalar_differential=False) for i, v in enumerate(getters)]
(w / 'samples.json').write_text(json.dumps(samples))
commands = [dict(op='link',functions=names[:2],require_all=True),dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-before.txt'),dict(op='link',functions=names[2:],require_all=False),dict(op='exec',argv=['/map-workload'],native_stdout='maps.csv',stdout='/output/maps-first.csv'),dict(op='exec',argv=['/library-admission','/members.json'],native_stdout='console.csv',stdout='/output/console-first.csv'),dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-after.txt'),dict(op='unlink',functions=names,require_all=True),dict(op='rollback'),dict(op='exec',argv=['/map-workload'],native_stdout='maps.csv',stdout='/output/maps-restored.csv'),dict(op='exec',argv=['/library-admission','/members.json'],native_stdout='console.csv',stdout='/output/console-restored.csv'),dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-restored.txt'),dict(op='unlink',functions=names,require_all=True)]
(w/'commands.jsonl').write_text(''.join(json.dumps(v)+'\n'for v in commands))
plan=dict(image=str((base/'framework-image-final/arch/x86/boot/bzImage').resolve()),controller='controller',manager='manager.o',files={'controller':str(controller),'manager.o':str(manager),'map-workload':str(w/'map-workload'),'console':str(w/'console'),'library-admission':str(w/'library-admission'),'members.json':str(w/'members.json'),**member_files,'credential-workload':str((base/'credential-workload').resolve()),'sample-plan.json':str(w/'samples.json'),'sample-observer.o':str(Path('.build/rt-unicode-batches-20261020-01/batches/sample-observer.o').resolve())},sessions=[dict(catalog=str(w/'catalog.json'),commands=str(w/'commands.jsonl'),environment='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/sample-observer.o')],native='/credential-workload > /output/credentials.txt && /map-workload > /output/maps.csv && /console > /output/console.csv',compare=[dict(native='console.csv',compiled='console-'+phase+'.csv')for phase in ('first','restored')]+[dict(native='maps.csv',compiled='maps-'+phase+'.csv')for phase in ('first','restored')]+[dict(native='credentials.txt',compiled='credentials-'+phase+'.txt')for phase in ('before','after','restored')])
(w/'plan.json').write_text(json.dumps(plan,indent=2))
run('run',['python3','tools/rt.py','run','--plan',w/'plan.json','--work',w/args.tag,'--out',r/args.tag,'--guest-jobs','1'])
