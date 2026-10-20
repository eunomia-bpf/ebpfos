#!/usr/bin/env python3
"""Publish the prepared parameter query through the public runtime framework."""
import argparse,gzip,json,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path('.').resolve()))
from runtime.batch import build_runtime
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--work',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--prepared',type=Path,required=True)
p.add_argument('--tag',default='guest')
a=p.parse_args();w,r=a.work.resolve(),a.out.resolve()
w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
base=Path('.build/rt-credential-batches-20261020-01')
def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True)
 (r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()))
 print(label,q.returncode,q.stdout[-1000:],q.stderr[-1800:],flush=True);q.check_returncode()
run('arguments-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-I','kernel/tools/lib','-I','kernel/tools/include',Path(__file__).with_name('arguments.c'),'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'arguments-workload'])
for variant in range(3):
 run('arguments-bpf-'+str(variant),['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-DWRONG='+str(variant),'-I','kernel/tools/lib','-c',Path(__file__).with_name('arguments.bpf.c'),'-o',w/('arguments-'+str(variant)+'.o')])
prepared=[v for v in json.loads(a.prepared.read_text())if v['status']=='emitted']
assert [v['function']for v in prepared]==['btf_param_match_suffix']
getters=[v for v in json.loads(Path('.build/rt-unicode-batches-20261020-01/credential-regression/functions.json').read_text())if v['function']in ['__x64_sys_getuid','__x64_sys_geteuid']]
assert len(getters)==2
catalog=getters+prepared;names=[v['function']for v in catalog]
(w/'catalog.json').write_text(json.dumps(catalog))
rt,rr=w/'runtime',r/'runtime';rt.mkdir(exist_ok=True);rr.mkdir(exist_ok=True)
controller,manager=build_runtime([catalog],(base/'runtime-inputs.json').resolve(),rt,rr)
(w/'samples.json').write_text(json.dumps([dict(function=v['function'],slot=i,result_bits=v['site']['result_bits'],scalar_differential=False)for i,v in enumerate(catalog)]))
commands=[
 dict(op='link',functions=names[:2],require_all=True),
 dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-before.txt'),
 dict(op='link',functions=names[2:],require_all=True),
 dict(op='exec',argv=['/arguments-workload'],native_stdout='arguments.csv',stdout='/output/arguments-first.csv'),
 dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-after.txt'),
 dict(op='unlink',functions=names,require_all=True),dict(op='rollback'),
 dict(op='exec',argv=['/arguments-workload'],native_stdout='arguments.csv',stdout='/output/arguments-restored.csv'),
 dict(op='exec',argv=['/credential-workload'],native_stdout='credentials.txt',stdout='/output/credentials-restored.txt'),
 dict(op='unlink',functions=names,require_all=True)]
(w/'commands.jsonl').write_text(''.join(json.dumps(v)+'\n'for v in commands))
plan=dict(image=str((base/'framework-image-final/arch/x86/boot/bzImage').resolve()),controller='controller',manager='manager.o',
 files={**{'arguments-'+str(i)+'.o':str(w/('arguments-'+str(i)+'.o'))for i in range(3)},'controller':str(controller),'manager.o':str(manager),'arguments-workload':str(w/'arguments-workload'),
 'credential-workload':str((base/'credential-workload').resolve()),'sample-plan.json':str(w/'samples.json'),
 'sample-observer.o':str(Path('.build/rt-unicode-batches-20261020-01/batches/sample-observer.o').resolve())},
 sessions=[dict(catalog=str(w/'catalog.json'),commands=str(w/'commands.jsonl'),environment='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/sample-observer.o')],
 native='/credential-workload > /output/credentials.txt && /arguments-workload > /output/arguments.csv',
 compare=[dict(native='arguments.csv',compiled='arguments-'+phase+'.csv')for phase in ('first','restored')]+[dict(native='credentials.txt',compiled='credentials-'+phase+'.txt')for phase in ('before','after','restored')])
(w/'plan.json').write_text(json.dumps(plan,indent=2))
run('run',['python3','tools/rt.py','run','--plan',w/'plan.json','--work',w/a.tag,'--out',r/a.tag,'--guest-jobs','1'])
