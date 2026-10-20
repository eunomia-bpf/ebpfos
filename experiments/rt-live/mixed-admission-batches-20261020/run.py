#!/usr/bin/env python3
"""Check atomic refusal, history and later publication of newly verified initializers."""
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
parser.add_argument('--prepare-only',action='store_true')
args = parser.parse_args()
w = args.work.resolve()
w.mkdir(parents=True, exist_ok=True)
r = args.out.resolve()
r.mkdir(parents=True, exist_ok=True)
s = Path('experiments/rt-live/mixed-admission-batches-20261020')
base = Path('.build/rt-credential-batches-20261020-01')

def run(label, a):
    a = list(map(str, a))
    p = subprocess.run(a, capture_output=True)
    (r / (label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=a, rc=p.returncode, stdout=p.stdout.decode(errors='replace'), stderr=p.stderr.decode(errors='replace'))).encode()))
    print(label, p.returncode, p.stdout.decode()[-700:], p.stderr.decode()[-1800:], flush=True)
    p.check_returncode()
run('map-driver-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-I','kernel/tools/lib','-I','kernel/tools/include',s.parent/'map-delete-batches-20261020/maps.c','.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'map-workload'])
run('arena-driver-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-I','kernel/tools/lib','-I','kernel/tools/include','-I','.build/rt-credential-framework-image-20261020-01/source/tools/include/uapi',s/'arenas.c','.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'arena-workload'])
raw=args.prepared.read_bytes()
catalog=json.loads(gzip.decompress(raw)if args.prepared.suffix=='.gz'else raw)
prepared = [v for v in catalog if v['status'] == 'emitted']
assert len(prepared)==2
array=json.loads(gzip.decompress(Path('results/rt-map-delete-batches-20261020-01/prepare/functions.json.gz').read_bytes()))
prepared += [v for v in array if v['function']=='array_map_delete_elem']
bad=json.loads(gzip.decompress(Path('results/rt-btf-lookup-batches-20261020-01/prepare/functions.json.gz').read_bytes()))
refused=next(v for v in bad if v['function']=='btf_check_sorted')
getters = json.loads(Path('.build/rt-unicode-batches-20261020-01/credential-regression/functions.json').read_text())
getters = [v for v in getters if v['function'] in ['__x64_sys_getuid', '__x64_sys_geteuid']]
assert len(getters) == 2
catalog = getters + prepared + [refused]
names = [v['function'] for v in catalog]
(w / 'catalog.json').write_text(json.dumps(catalog))
rt = w / 'runtime'
rr = r / 'runtime'
rt.mkdir(exist_ok=True)
rr.mkdir(exist_ok=True)
controller, manager = build_runtime([catalog], (base / 'runtime-inputs.json').resolve(), rt, rr)
samples = [dict(function=v['function'], slot=i, result_bits=v['site']['result_bits'], scalar_differential=False) for i, v in enumerate(catalog)]
(w / 'samples.json').write_text(json.dumps(samples))
def execute(program,native,output):return dict(op='exec',argv=['/'+program+'-workload'],native_stdout=native,stdout='/output/'+output)
old=names[:2];fresh=[v['function']for v in prepared];good=old+fresh
commands=[dict(op='link',functions=old,require_all=True),execute('credential','credentials.txt','credentials-before.txt'),dict(op='link',functions=['range_tree_init','btf_check_sorted','array_map_delete_elem'],require_all=True),dict(op='status'),execute('credential','credentials.txt','credentials-preserved.txt'),execute('map','maps.csv','maps-refused.csv'),execute('arena','arenas.csv','arenas-refused.csv'),dict(op='rollback'),dict(op='link',functions=old,require_all=True),execute('credential','credentials.txt','credentials-relinked.txt'),dict(op='link',functions=fresh,require_all=True),execute('map','maps.csv','maps-active.csv'),execute('arena','arenas.csv','arenas-active.csv'),execute('credential','credentials.txt','credentials-active.txt'),dict(op='unlink',functions=good,require_all=True),dict(op='rollback'),execute('map','maps.csv','maps-restored.csv'),execute('arena','arenas.csv','arenas-restored.csv'),execute('credential','credentials.txt','credentials-restored.txt'),dict(op='unlink',functions=good,require_all=True),dict(op='status')]
(w/'commands.jsonl').write_text(''.join(json.dumps(v)+'\n'for v in commands))
plan=dict(image=str((base/'framework-image-final/arch/x86/boot/bzImage').resolve()),controller='controller',manager='manager.o',files={'controller':str(controller),'manager.o':str(manager),'map-workload':str(w/'map-workload'),'arena-workload':str(w/'arena-workload'),'credential-workload':str((base/'credential-workload').resolve()),'sample-plan.json':str(w/'samples.json'),'sample-observer.o':str(Path('.build/rt-unicode-batches-20261020-01/batches/sample-observer.o').resolve())},sessions=[dict(catalog=str(w/'catalog.json'),commands=str(w/'commands.jsonl'),environment='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/sample-observer.o')],native='/credential-workload > /output/credentials.txt && /map-workload > /output/maps.csv && /arena-workload > /output/arenas.csv',compare=[dict(native=n+'.csv',compiled=n+'-'+phase+'.csv')for n in ['maps','arenas']for phase in ['refused','active','restored']]+[dict(native='credentials.txt',compiled='credentials-'+phase+'.txt')for phase in ['before','preserved','relinked','active','restored']])
plan['sessions'][0]['expect']=[{},{},{'errno':-125}]
(w/'plan.json').write_text(json.dumps(plan,indent=2))
if not args.prepare_only:run('run',['python3','tools/rt.py','run','--plan',w/'plan.json','--work',w/args.tag,'--out',r/args.tag,'--guest-jobs','1'])
