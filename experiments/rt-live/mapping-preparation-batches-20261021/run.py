#!/usr/bin/env python3
"""Publish a mapping-state initializer alongside a resident component."""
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
s = Path('experiments/rt-live/mapping-preparation-batches-20261021')
base = Path('.build/rt-credential-batches-20261020-01')

def run(label, a):
    a = list(map(str, a))
    p = subprocess.run(a, capture_output=True)
    (r / (label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=a, rc=p.returncode, stdout=p.stdout.decode(errors='replace'), stderr=p.stderr.decode(errors='replace'))).encode()))
    print(label, p.returncode, p.stdout.decode()[-700:], p.stderr.decode()[-1800:], flush=True)
    p.check_returncode()
run('map-driver-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-I','kernel/tools/lib','-I','kernel/tools/include','-I','.build/rt-credential-framework-image-20261020-01/source/tools/include/uapi',Path('experiments/rt-live/process-init-batches-20261021/processes.c'),'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-lm','-o',w/'map-workload'])
run('hotplug-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static',Path('experiments/rt-live/pathname-state-batches-20261020/hotplug.c'),'-o',w/'hotplug'])
raw=args.prepared.read_bytes()
catalog=json.loads(gzip.decompress(raw)if args.prepared.suffix=='.gz'else raw)
prepared = [v for v in catalog if v['status']=='emitted']
assert [v['function']for v in prepared]==['unlink_file_vma_batch_init']
resident=json.loads(gzip.decompress(Path('results/rt-acpi-resource-batches-20261021-01/functions.json.gz').read_bytes()))
prepared=[v for v in resident if v['function']=='acpi_dev_ioresource_flags']+prepared
assert len(prepared)==2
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
commands = [dict(op='link',functions=names[:2],require_all=True),dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-before.txt'),dict(op='link',functions=names[2:],require_all=True),dict(op='exec',argv=['/map-workload'],native_stdout='maps.csv',stdout='/output/maps-first.csv'),dict(op='exec',argv=['/hotplug'],native_stdout='hotplug.csv',stdout='/output/hotplug-first.csv'),dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-after.txt'),dict(op='unlink',functions=names,require_all=True),dict(op='rollback'),dict(op='exec',argv=['/map-workload'],native_stdout='maps.csv',stdout='/output/maps-restored.csv'),dict(op='exec',argv=['/hotplug'],native_stdout='hotplug.csv',stdout='/output/hotplug-restored.csv'),dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-restored.txt'),dict(op='unlink',functions=names,require_all=True)]
leaves=['acpi_dev_ioresource_flags']
commands[2]['functions']=leaves
commands.insert(3,dict(op='link',functions=['acpi_dev_ioresource_flags']+[n for n in names[2:]if n not in leaves],require_all=True))
(w/'commands.jsonl').write_text(''.join(json.dumps(v)+'\n'for v in commands))
plan=dict(image=str((base/'framework-image-final/arch/x86/boot/bzImage').resolve()),controller='controller',manager='manager.o',files={'controller':str(controller),'manager.o':str(manager),'map-workload':str(w/'map-workload'),'hotplug':str(w/'hotplug'),'credential-workload':str((base/'credential-workload').resolve()),'sample-plan.json':str(w/'samples.json'),'sample-observer.o':str(Path('.build/rt-unicode-batches-20261020-01/batches/sample-observer.o').resolve())},sessions=[dict(catalog=str(w/'catalog.json'),commands=str(w/'commands.jsonl'),environment='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/sample-observer.o')],native='/credential-workload > /output/credentials.txt && /map-workload > /output/maps.csv && /hotplug > /output/hotplug.csv',compare=[dict(native='hotplug.csv',compiled='hotplug-'+phase+'.csv')for phase in ('first','restored')]+[dict(native='maps.csv',compiled='maps-'+phase+'.csv')for phase in ('first','restored')]+[dict(native='credentials.txt',compiled='credentials-'+phase+'.txt')for phase in ('before','after','restored')])
(w/'plan.json').write_text(json.dumps(plan,indent=2))
run('run',['python3','tools/rt.py','run','--plan',w/'plan.json','--work',w/args.tag,'--out',r/args.tag,'--guest-jobs','1'])
