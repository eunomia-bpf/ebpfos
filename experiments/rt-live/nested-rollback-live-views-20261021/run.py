#!/usr/bin/env python3
"""Roll back two selections and republish resident versions while application views remain live."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
p.add_argument('--base',type=Path,default=Path('results/rt-pipe-pinned-pages-views-20261021-01'))
p.add_argument('--guest-work',type=Path,default=Path('/var/tmp/rt-nested-rollback-live-views-20261021-01/guests'))
p.add_argument('--runs',nargs='+',choices=['receipt-observed','priced-1','priced-2'],default=['receipt-observed','priced-1','priced-2'])
a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent
def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True)
 (r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()))
 print(label,q.returncode,q.stdout[-200:],q.stderr[-400:],flush=True);q.check_returncode()
frozen=Path('.build/rt-recovery-retry-live-views-20261021-01').resolve()
for label in a.runs:
 plan=json.loads(gzip.decompress((a.base/label/'plan.json.gz').read_bytes()))
 plan['files']['controller']=str(frozen/'controller')
 plan['policy_oracle']='two overlapping process groups scan and sparsely read the same inode; immutable views select original or eager mmap/munmap; shared FIFO state is checked against separate native Linux'
 plan['files']['sqlite-app']=str(frozen/'application');plan['files']['sqlite3']=plan['files']['shared-test']=str(frozen/'reader');plan['files']['recovery-probe']=str(frozen/'recovery-probe')
 original=[json.loads(v)for v in Path(plan['sessions'][0]['commands']).read_text().splitlines()];commands=[];insertions=[]
 for i,command in enumerate(original):
  commands.append(command)
  if i in [4,6]:
   first=len(commands);phase='original'if i==4 else'eager'
   previous={'__x64_sys_mmap':2 if i==4 else 4,'__x64_sys_munmap':3 if i==4 else 5}
   selected={'__x64_sys_mmap':4 if i==4 else 6,'__x64_sys_munmap':5 if i==4 else 7}
   stages=[
    ('rollback_first',dict(op='rollback')),
    ('rollback_second',dict(op='rollback')),
    ('status',dict(op='status',lifetimes=True)),
    ('job',dict(op='job_status')),
    ('probe',dict(op='exec',argv=['/recovery-probe'],native_stdout='recovery-probe.csv',stdout='/output/nested-probe-'+phase+'.csv')),
    ('relink_first',dict(op='link',functions=['__x64_sys_mmap','__x64_sys_munmap'],candidates=previous,require_all=True)),
    ('relink_second',dict(op='link',functions=['__x64_sys_mmap','__x64_sys_munmap'],candidates=selected,require_all=True)),
    ('restored',dict(op='status',lifetimes=True))]
   commands.extend(command for key,command in stages)
   insertions.append(dict(phase=phase,before_command=first-1,**{key+'_command':first+j for j,(key,command)in enumerate(stages)}))

 path=w/(label+'-commands.jsonl');path.write_text(''.join(json.dumps(v)+'\n'for v in commands));plan['sessions'][0]['commands']=str(path)
 plan['native']+='\n/recovery-probe > /output/recovery-probe.csv\n'
 plan['compare'] += [dict(native='recovery-probe.csv',compiled='nested-probe-'+phase+'.csv')for phase in ['original','eager']]
 (r/(label+'-insertions.json.gz')).write_bytes(gzip.compress(json.dumps(insertions).encode()))
 (r/(label+'-commands.jsonl.gz')).write_bytes(gzip.compress(path.read_bytes()));path=w/(label+'-plan.json');path.write_text(json.dumps(plan,indent=2))
 run(label,['python3','tools/rt.py','run','--plan',path,'--work',a.guest_work.resolve()/label,'--out',r/label,'--guest-jobs','1'])
