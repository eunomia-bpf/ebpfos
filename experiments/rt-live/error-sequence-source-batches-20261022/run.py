#!/usr/bin/env python3
"""Retain resident exports when original error sequence offers have no native entry site."""
from pathlib import Path
import sys, subprocess, json, gzip, csv
sys.path.insert(0, str(Path('.').resolve()))
from runtime.batch import build_runtime
import argparse
parser = argparse.ArgumentParser()
parser.add_argument('--work', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--prepared', type=Path, required=True)
parser.add_argument('--tag', default='guest-errors')
parser.add_argument('--guest-work',type=Path,default=Path('/var/tmp/rt-error-sequence-source-batches-20261022-01/guests'))
args = parser.parse_args()
w = args.work.resolve()
w.mkdir(parents=True, exist_ok=True)
r = args.out.resolve()
r.mkdir(parents=True, exist_ok=True)
s = Path('experiments/rt-live/writeback-error-batches-20261021')
base = Path('.build/rt-credential-batches-20261020-01')

def run(label, a):
    a = list(map(str, a))
    p = subprocess.run(a, capture_output=True)
    (r / (args.tag + '-' + label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=a, rc=p.returncode, stdout=p.stdout.decode(errors='replace'), stderr=p.stderr.decode(errors='replace'))).encode()))
    print(label, p.returncode, p.stdout.decode()[-700:], p.stderr.decode()[-1800:], flush=True)
    p.check_returncode()
run('map-driver-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-I','kernel/tools/lib','-I','kernel/tools/include','-I','.build/rt-credential-framework-image-20261020-01/source/tools/include/uapi',Path('experiments/rt-live/process-init-batches-20261021/processes.c'),'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-lm','-o',w/'map-workload'])
run('console-build',['clang-18','-pthread','-O2','-g','-Wall','-Wextra','-Werror','-static','-I','kernel/tools/lib','-I','kernel/tools/include','-I','.build/rt-credential-framework-image-20261020-01/source/tools/include/uapi',s/'console.c','.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-lm','-o',w/'console'])
raw=args.prepared.read_bytes()
catalog=json.loads(gzip.decompress(raw)if args.prepared.suffix=='.gz'else raw)
prepared = [v for v in catalog if v['status']=='emitted']
assert not prepared

getters = json.loads(Path('.build/rt-unicode-batches-20261020-01/credential-regression/functions.json').read_text())
getters = [v for v in getters if v['function'] in ['__x64_sys_getuid', '__x64_sys_geteuid']]
assert len(getters) == 2
refused=[v for v in catalog if v['status']!='emitted']
catalog = getters + prepared + refused
names = [v['function'] for v in getters+prepared]
(w / 'catalog.json').write_text(json.dumps(catalog))
rt = w / 'runtime'
rr = r / 'runtime'
rt.mkdir(exist_ok=True)
rr.mkdir(exist_ok=True)
controller, manager = build_runtime([catalog], (base / 'runtime-inputs.json').resolve(), rt, rr)
samples = [dict(function=v['function'], slot=i, result_bits=v['site']['result_bits'], scalar_differential=False) for i, v in enumerate(getters+prepared)]
(w / 'samples.json').write_text(json.dumps(samples))
commands = [
 dict(op='link',functions=names[:2],require_all=True),
 dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-before.txt'),
 dict(op='link',functions=[v['function']for v in prepared+refused],require_all=False),
 dict(op='exec',argv=['/map-workload'],native_stdout='maps.csv',stdout='/output/maps-first.csv'),
 dict(op='exec',argv=['/console'],native_stdout='console.csv',stdout='/output/console-first.csv'),
 dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-after.txt'),
 dict(op='unlink',functions=names,require_all=True),
 dict(op='rollback'),
 dict(op='exec',argv=['/map-workload'],native_stdout='maps.csv',stdout='/output/maps-restored.csv'),
 dict(op='exec',argv=['/console'],native_stdout='console.csv',stdout='/output/console-restored.csv'),
 dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-restored.txt'),
 dict(op='unlink',functions=names,require_all=True)]
(w/'commands.jsonl').write_text(''.join(json.dumps(v)+'\n'for v in commands))
plan=dict(image=str((base/'framework-image-final/arch/x86/boot/bzImage').resolve()),controller='controller',manager='manager.o',files={'controller':str(controller),'manager.o':str(manager),'map-workload':str(w/'map-workload'),'console':str(w/'console'),'credential-workload':str((base/'credential-workload').resolve()),'sample-plan.json':str(w/'samples.json'),'sample-observer.o':str(Path('.build/rt-unicode-batches-20261020-01/batches/sample-observer.o').resolve())},sessions=[dict(catalog=str(w/'catalog.json'),commands=str(w/'commands.jsonl'),environment='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/sample-observer.o')],native='/credential-workload > /output/credentials.txt && /map-workload > /output/maps.csv && /console > /output/console.csv',compare=[dict(native='console.csv',compiled='console-'+phase+'.csv')for phase in ('first','restored')]+[dict(native='maps.csv',compiled='maps-'+phase+'.csv')for phase in ('first','restored')]+[dict(native='credentials.txt',compiled='credentials-'+phase+'.txt')for phase in ('before','after','restored')])
(w/'plan.json').write_text(json.dumps(plan,indent=2))
run('run',['python3','tools/rt.py','run','--plan',w/'plan.json','--work',args.guest_work.resolve()/args.tag,'--out',r/args.tag,'--guest-jobs','1'])
session=r/args.tag/'compiled/session-0'
replies=[json.loads(v)for v in gzip.decompress((session/'commands.jsonl.gz').read_bytes()).decode().splitlines()]
assert set(replies[2]['active'])==set(names) and replies[0]['bindings']==replies[2]['bindings']==replies[7]['bindings']
assert len(replies[2]['functions'])==5 and not any(v['applied']for v in replies[2]['functions'])
argv=['llvm-objdump-18','-d','--no-show-raw-insn','--disassemble-symbols=errseq_set,errseq_sample,errseq_check,errseq_check_and_advance',str(base/'framework-image-final/vmlinux')]
run('entry-bodies',argv)
record=json.loads(gzip.decompress((r/(args.tag+'-entry-bodies-command.json.gz')).read_bytes()))
(r/'entry-bodies.disassembly.gz').write_bytes(gzip.compress(record['stdout'].encode()))
