#!/usr/bin/env python3
"""Refuse an incomplete replacement, reclaim it and retry while retained versions keep calling."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent;fixture=here.parent/'live-credential-batch-process-20261022'

def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-500:],q.stderr[-1200:],flush=True);q.check_returncode()

build=json.loads(gzip.decompress(Path('results/rt-distinct-components-20261018-01/groups-controller-build/controller.log.gz').read_bytes()).split(b'\n',1)[0])['argv'];inputs=json.loads(Path('.build/rt-credential-batches-20261020-01/runtime-inputs.json').read_text())
build=[('-I'+inputs['sdk']+v[v.index('/kernel-source/')+len('/kernel-source'):]if v.startswith('-I')and'/kernel-source/'in v else inputs['authority_load']if v.endswith('/field_authority_load.o')else inputs['authority']if v.endswith('/field_authority.o')else v)for v in build]
build[build.index('-o')+1]=str(w/'controller');build[build.index('-I/usr/lib/llvm-18/include')+1]=str(here.parent/'ondemand_switch.cpp');run('controller-build',build)
run('priority-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-pthread',fixture/'priority.c','-o',w/'priority'])
for name in ['shared-race','live-race']:
 run(name+'-build',['clang-18','-O2','-g','-Wall','-Wextra','-static','-pthread',*[v for v in build if v.startswith('-I')],*(['-DLIVE_WORKLOAD','-DROUNDS=8192','-DOUTPUT_PREFIX="live-race"']if name=='live-race'else[]),fixture/'shared_race.c',Path('.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve(),'-lelf','-lz','-lzstd','-o',w/name])
offers=json.loads(gzip.decompress((r/'functions.json.gz').read_bytes()));functions=['__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min','__x64_sys_umask','__x64_sys_personality','__x64_sys_getgid','__x64_sys_getegid','__x64_sys_getcpu'];assert len(offers)==7 and {v['function']for v in offers if v['status']=='emitted'}==set(functions)
catalog=w/'catalog.json';catalog.write_text(json.dumps(offers));bad=[dict(v)for v in offers];wrong=next(v for v in bad if v['function']=='__x64_sys_getcpu');donor=next(v for v in bad if v['function']=='__x64_sys_umask');wrong['object']=donor['object'];wrong['fields']=donor['fields'];badcatalog=w/'incomplete-catalog.json';badcatalog.write_text(json.dumps(bad));(r/'incomplete-functions.json.gz').write_bytes(gzip.compress(json.dumps(bad).encode()));sample=w/'sample.json';sample.write_text(json.dumps([dict(function=n,slot=i,result_bits=64,scalar_differential=False)for i,n in enumerate(functions)]))
commands=[dict(op='status',lifetimes=True),dict(op='link',functions=functions,require_all=True),dict(op='link',functions=functions,catalog=str(catalog),require_all=True),
 dict(op='spawn',argv=['/live-race'],inherit_views=[1,2],ready=True,stdout='/output/live.csv'),
 dict(op='exec',argv=['/live-race','--snapshot','before'],native_stdout='snapshot-before.csv',stdout='/output/snapshot-before.csv'),dict(op='job_status'),
 dict(op='link',functions=functions,catalog=str(badcatalog),require_all=True,expect_errno=-125),
 dict(op='status',lifetimes=True),
 dict(op='exec',argv=['/live-race','--snapshot','refused'],native_stdout='snapshot-refused.csv',stdout='/output/snapshot-refused.csv'),dict(op='job_status'),
 dict(op='exec',argv=['/priority'],native_stdout='priority.csv',stdout='/output/priority-preserved.csv'),
 dict(op='retire',functions=functions[:-1],candidates={n:14+i for i,n in enumerate(functions[:-1])}),dict(op='status',lifetimes=True,lifetime_wait_ms=5000),
 dict(op='exec',argv=['/live-race','--snapshot','cold-retired'],native_stdout='snapshot-cold-retired.csv',stdout='/output/snapshot-cold-retired.csv'),dict(op='job_status'),
 dict(op='link',functions=functions,catalog=str(catalog),require_all=True),
 dict(op='exec',argv=['/live-race','--snapshot','published'],native_stdout='snapshot-published.csv',stdout='/output/snapshot-published.csv'),dict(op='job_status'),
 dict(op='exec',argv=['/shared-race'],inherit_views=[1,3],native_stdout='foreground.csv',stdout='/output/foreground.csv'),
 dict(op='exec',argv=['/priority'],native_stdout='priority.csv',stdout='/output/priority-new.csv'),
 dict(op='rollback'),dict(op='exec',argv=['/live-race','--snapshot','restored'],native_stdout='snapshot-restored.csv',stdout='/output/snapshot-restored.csv'),dict(op='job_status'),
 dict(op='retire',functions=functions,candidates={n:20+i for i,n in enumerate(functions)}),dict(op='status',lifetimes=True,lifetime_wait_ms=5000),
 dict(op='exec',argv=['/live-race','--snapshot','retired'],native_stdout='snapshot-retired.csv',stdout='/output/snapshot-retired.csv'),dict(op='job_status'),
 dict(op='exec',argv=['/priority'],native_stdout='priority.csv',stdout='/output/priority-restored.csv'),dict(op='join'),
 dict(op='status',lifetimes=True),dict(op='rollback'),dict(op='rollback'),dict(op='retire',functions=functions),dict(op='status',lifetimes=True,lifetime_wait_ms=5000)]
path=w/'commands.jsonl';path.write_text(''.join(json.dumps(v)+'\n'for v in commands));base=json.loads(gzip.decompress(Path('results/rt-cpu-output-source-batches-20261022-01/shared/plan.json.gz').read_bytes()));files={name:base['files'][name]for name in ['manager.o','task-manager.o','observer.o']};files.update({'controller':str(w/'controller'),'priority':str(w/'priority'),'live-race':str(w/'live-race'),'shared-race':str(w/'shared-race'),'sample.json':str(sample)})
native = """/live-race > /output/live.csv &
worker=$!
while [ ! -e /output/live-race-ready ]; do
 kill -0 "$worker" || exit 1
 /bin/busybox sleep 0.01
done
/live-race --snapshot before > /output/snapshot-before.csv || exit 1
/live-race --snapshot refused > /output/snapshot-refused.csv || exit 1
/priority > /output/priority.csv || exit 1
/live-race --snapshot cold-retired > /output/snapshot-cold-retired.csv || exit 1
/live-race --snapshot published > /output/snapshot-published.csv || exit 1
/shared-race > /output/foreground.csv || exit 1
/priority > /output/priority.csv || exit 1
/live-race --snapshot restored > /output/snapshot-restored.csv || exit 1
/live-race --snapshot retired > /output/snapshot-retired.csv || exit 1
wait "$worker" || exit 1
"""
plan=dict(image=base['image'],controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,sessions=[dict(scope='task',catalog=str(catalog),commands=str(path),environment='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o')],native=native,compare=[dict(native='priority.csv',compiled=n+'.csv')for n in ['priority-preserved','priority-new','priority-restored']]+[dict(native=n+'.csv',compiled=n+'.csv')for n in ['live','foreground']]+[dict(native='snapshot-'+n+'.csv',compiled='snapshot-'+n+'.csv')for n in ['before','refused','cold-retired','published','restored','retired']])
path=w/'plan.json';path.write_text(json.dumps(plan,indent=2));run('matched',['python3','tools/rt.py','run','--plan',path,'--work',w/'guests','--out',r/'matched','--guest-jobs','1'])
