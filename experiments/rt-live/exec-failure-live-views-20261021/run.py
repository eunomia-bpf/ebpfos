#!/usr/bin/env python3
"""Keep selection unchanged after failed executable launches without requested rollback."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
p.add_argument('--base',type=Path,default=Path('results/rt-pipe-pinned-pages-views-20261021-01'))
p.add_argument('--guest-work',type=Path,default=Path('/var/tmp/rt-exec-failure-live-views-20261021-01/guests'))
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
 plan['files']['sqlite-app']=str(frozen/'application');plan['files']['sqlite3']=plan['files']['shared-test']=str(frozen/'reader');plan['files']['failure-probe']=str(Path('.build/rt-rollback-live-views-20261021-01/rollback-probe').resolve())
 original=[json.loads(v)for v in Path(plan['sessions'][0]['commands']).read_text().splitlines()];commands=[];insertions=[]
 for i,command in enumerate(original):
  commands.append(command)
  if i in [4,6]:
   first=len(commands);phase='original'if i==4 else'eager'
   stages=[
    ('implicit',dict(op='exec',argv=['/rt-missing-workload'],native_stdout='exec-failure.txt',stdout='/output/failure-'+phase+'-implicit.csv',expect_errno=-10)),
    ('explicit',dict(op='exec',argv=['/rt-missing-workload'],native_stdout='exec-failure.txt',stdout='/output/failure-'+phase+'-explicit.csv',rollback_on_failure=False,expect_errno=-10)),
    ('status',dict(op='status',lifetimes=True)),
    ('job',dict(op='job_status')),
    ('probe',dict(op='exec',argv=['/failure-probe'],native_stdout='failure-probe.csv',stdout='/output/failure-'+phase+'-success.csv'))]
   commands.extend(command for key,command in stages)
   insertions.append(dict(phase=phase,before_command=first-1,**{key+'_command':first+j for j,(key,command)in enumerate(stages)}))

 path=w/(label+'-commands.jsonl');path.write_text(''.join(json.dumps(v)+'\n'for v in commands));plan['sessions'][0]['commands']=str(path)
 plan['native']+='\nif /rt-missing-workload > /output/exec-failure.txt; then exit 90; else test \"$?\" -eq 127; fi\n/failure-probe > /output/failure-probe.csv\n'
 plan['compare'] += [dict(native='failure-probe.csv'if state=='success'else'exec-failure.txt',compiled='failure-'+phase+'-'+state+'.csv')for phase in ['original','eager']for state in ['implicit','explicit','success']]
 (r/(label+'-insertions.json.gz')).write_bytes(gzip.compress(json.dumps(insertions).encode()))
 (r/(label+'-commands.jsonl.gz')).write_bytes(gzip.compress(path.read_bytes()));path=w/(label+'-plan.json');path.write_text(json.dumps(plan,indent=2))
 run(label,['python3','tools/rt.py','run','--plan',path,'--work',a.guest_work.resolve()/label,'--out',r/label,'--guest-jobs','1'])
