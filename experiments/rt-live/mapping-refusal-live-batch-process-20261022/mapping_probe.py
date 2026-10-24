#!/usr/bin/env python3
"""Measure per-process mapping benefit on the current L1 with a resident state batch."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
p.add_argument('--prepared',type=Path,required=True)
p.add_argument('--base',type=Path,default=Path('results/rt-pipe-pinned-pages-views-20261021-01'))
p.add_argument('--guest-work',type=Path,default=Path('/var/tmp/rt-mapping-refusal-live-batch-process-20261022-probe-guests'))
p.add_argument('--runs',nargs='+',choices=['receipt-observed','priced-1','priced-2'],default=['receipt-observed'])
a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent;fixture=here.parent/'racing-fs-batch-process-benefit-20261022'
def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True)
 (r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()))
 print(label,q.returncode,q.stdout[-200:],q.stderr[-400:],flush=True);q.check_returncode()
build=json.loads(gzip.decompress(Path('results/rt-distinct-components-20261018-01/groups-controller-build/controller.log.gz').read_bytes()).split(b'\n',1)[0])['argv']
inputs=json.loads(Path('.build/rt-credential-batches-20261020-01/runtime-inputs.json').read_text())
build=[('-I'+inputs['sdk']+v[v.index('/kernel-source/')+len('/kernel-source'):]if v.startswith('-I')and'/kernel-source/'in v else inputs['authority_load']if v.endswith('/field_authority_load.o')else inputs['authority']if v.endswith('/field_authority.o')else v)for v in build]
build[build.index('-o')+1]=str(w/'controller');build[build.index('-I/usr/lib/llvm-18/include')+1]=str(here.parent/'ondemand_switch.cpp');run('controller-build',build)
run('probe-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-pthread',fixture/'probe.c','-o',w/'orphan-probe'])
run('priority-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-pthread',fixture/'priority.c','-o',w/'priority'])
run('dual-priority-build',['clang-18','-O2','-g','-Wall','-Wextra','-static','-pthread',*[v for v in build if v.startswith('-I')],fixture/'dual_priority.c',Path('.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve(),'-lelf','-lz','-lzstd','-o',w/'dual-priority'])
run('shared-fs-build',['clang-18','-O2','-g','-Wall','-Wextra','-static','-pthread',*[v for v in build if v.startswith('-I')],fixture/'shared_fs.c',Path('.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve(),'-lelf','-lz','-lzstd','-o',w/'shared-fs'])
run('shared-race-build',['clang-18','-O2','-g','-Wall','-Wextra','-static','-pthread',*[v for v in build if v.startswith('-I')],fixture/'shared_race.c',Path('.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a').resolve(),'-lelf','-lz','-lzstd','-o',w/'shared-race'])
raw=a.prepared.read_bytes();fresh=json.loads(gzip.decompress(raw)if a.prepared.suffix=='.gz'else raw)
functions=['__x64_sys_sched_get_priority_max','__x64_sys_sched_get_priority_min','__x64_sys_umask','__x64_sys_personality'];assert len(fresh)==4 and {v['function']for v in fresh}==set(functions)and all(v['status']=='emitted'for v in fresh)
catalog=w/'fresh.json';catalog.write_text(json.dumps(fresh))
frozen=Path('.build/rt-recovery-retry-live-views-20261021-01').resolve()
for label in a.runs:
 plan=json.loads(gzip.decompress((a.base/label/'plan.json.gz').read_bytes()))
 current=json.loads(gzip.decompress(Path('results/rt-file-sync-state-batch-process-20261022-01/matched/plan.json.gz').read_bytes()));plan['image']=current['image']
 for key in ['manager.o','task-manager.o']:plan['files'][key]=current['files'][key]
 if label=='receipt-observed':plan['files']['observer.o']=current['files']['observer.o']
 plan['files']['controller']=str(w/'controller')
 plan['policy_oracle']='two overlapping process groups scan and sparsely read the same inode; immutable views select original or eager mmap/munmap; shared FIFO state is checked against separate native Linux'
 plan['files']['sqlite-app']=str(frozen/'application');plan['files']['sqlite3']=plan['files']['shared-test']=str(frozen/'reader');plan['files']['failure-probe']=str(w/'orphan-probe')
 original=[json.loads(v)for v in Path(plan['sessions'][0]['commands']).read_text().splitlines()];commands=[];insertions=[]
 for i,command in enumerate(original):
  commands.append(command)
  if i in [4,6]:
   first=len(commands);phase='original'if i==4 else'eager'
   stages=[
    ('groups',dict(op='exec',argv=['/failure-probe','--thread-exec'],native_stdout='failure-probe.csv',stdout='/output/groups-'+phase+'.csv')),
    ('status',dict(op='status',lifetimes=True)),
    ('job',dict(op='job_status')),
    ('probe',dict(op='exec',argv=['/failure-probe'],native_stdout='failure-probe.csv',stdout='/output/failure-'+phase+'-success.csv'))]
   commands.extend(command for key,command in stages)
   insertions.append(dict(phase=phase,before_command=first-1,**{key+'_command':first+j for j,(key,command)in enumerate(stages)}))

 # Both workers have imported versions 3/4; keep loading outside the timed batches.
 before=next(i for i,v in enumerate(commands)if v['op']=='offer_view'and v.get('history')==0)
 stages=[dict(op='status',lifetimes=True),dict(op='link',functions=functions,catalog=str(catalog),require_all=True),
  dict(op='exec',argv=['/priority'],native_stdout='priority.csv',stdout='/output/priority.csv'),
  dict(op='link',functions=functions,catalog=str(catalog),require_all=True),
  dict(op='exec',argv=['/priority'],native_stdout='priority.csv',stdout='/output/priority-replacement.csv'),
  dict(op='exec',argv=['/dual-priority'],inherit_views=[1,2],native_stdout='dual-priority.csv',stdout='/output/dual-priority.csv'),
  dict(op='exec',argv=['/shared-fs'],inherit_views=[1,2],native_stdout='shared-fs.csv',stdout='/output/shared-fs.csv'),
  dict(op='exec',argv=['/shared-race'],inherit_views=[1,2],native_stdout='shared-race.csv',stdout='/output/shared-race.csv'),
  dict(op='job_status'),dict(op='status',lifetimes=True)]
 commands[before:before]=stages
 # Keep the selected priority component and its producer handles through every timed cell.
 joined=next(i for i,v in enumerate(commands)if v['op']=='join')+1
 removal=[dict(op='status',lifetimes=True),
  dict(op='exec',argv=['/priority'],native_stdout='priority.csv',stdout='/output/priority-after.csv'),
  dict(op='rollback'),
  dict(op='exec',argv=['/priority'],native_stdout='priority.csv',stdout='/output/priority-restored.csv'),
  dict(op='status',lifetimes=True),dict(op='rollback'),dict(op='retire',functions=functions),
  dict(op='status',lifetimes=True,lifetime_wait_ms=5000)]
 commands[joined:joined]=removal
 (r/(label+'-batch-position.json.gz')).write_bytes(gzip.compress(json.dumps(dict(first=before,count=len(stages),after_join=joined,after_count=len(removal),publication_before_timed_work=True,resident_through_timed_work=True)).encode()))
 plan['files']['priority']=str(w/'priority');plan['files']['dual-priority']=str(w/'dual-priority');plan['files']['shared-fs']=str(w/'shared-fs');plan['files']['shared-race']=str(w/'shared-race')
 if label=='receipt-observed':
  samples=json.loads(Path(plan['files']['sample.json']).read_text());samples += [dict(function=n,slot=2+i,result_bits=64,scalar_differential=False)for i,n in enumerate(functions)]
  sample=w/'sample.json';sample.write_text(json.dumps(samples));plan['files']['sample.json']=str(sample)
 path=w/(label+'-commands.jsonl');path.write_text(''.join(json.dumps(v)+'\n'for v in commands));plan['sessions'][0]['commands']=str(path)
 plan['native']+='\n/failure-probe --thread-exec > /output/failure-probe.csv\n/priority > /output/priority.csv\n/dual-priority > /output/dual-priority.csv\n/shared-fs > /output/shared-fs.csv\n/shared-race > /output/shared-race.csv\n'
 plan['compare'] += [dict(native='shared-race.csv',compiled='shared-race.csv'),dict(native='shared-fs.csv',compiled='shared-fs.csv'),dict(native='dual-priority.csv',compiled='dual-priority.csv'),dict(native='priority.csv',compiled='priority-pair-0.csv'),dict(native='priority.csv',compiled='priority-pair-1.csv'),dict(native='priority.csv',compiled='priority.csv'),dict(native='priority.csv',compiled='priority-after.csv'),dict(native='priority.csv',compiled='priority-replacement.csv'),dict(native='priority.csv',compiled='priority-restored.csv')]+[dict(native='failure-probe.csv',compiled='groups-'+phase+'.csv')for phase in ['original','eager']]+[dict(native='failure-probe.csv',compiled='failure-'+phase+'-success.csv')for phase in ['original','eager']]
 (r/(label+'-insertions.json.gz')).write_bytes(gzip.compress(json.dumps(insertions).encode()))
 (r/(label+'-commands.jsonl.gz')).write_bytes(gzip.compress(path.read_bytes()));path=w/(label+'-plan.json');path.write_text(json.dumps(plan,indent=2))
 run(label,['python3','tools/rt.py','run','--plan',path,'--work',a.guest_work.resolve()/label,'--out',r/label,'--guest-jobs','1'])
