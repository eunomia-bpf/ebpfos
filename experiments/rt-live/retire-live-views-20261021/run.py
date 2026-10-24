#!/usr/bin/env python3
"""Refuse a mixed retirement batch without dropping a usable resident candidate."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
p.add_argument('--base',type=Path,default=Path('results/rt-pipe-pinned-pages-views-20261021-01'))
p.add_argument('--guest-work',type=Path,default=Path('/var/tmp/rt-retire-live-views-20261021-01/guests'))
p.add_argument('--runs',nargs='+',choices=['receipt-observed','priced-1','priced-2'],default=['receipt-observed','priced-1','priced-2'])
p.add_argument('--reuse-builds',action='store_true');a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);here=Path(__file__).resolve().parent
def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True)
 (r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()))
 print(label,q.returncode,q.stdout[-200:],q.stderr[-400:],flush=True);q.check_returncode()
if not a.reuse_builds:
 build=json.loads(gzip.decompress(Path('results/rt-distinct-components-20261018-01/groups-controller-build/controller.log.gz').read_bytes()).split(b'\n',1)[0])['argv']
 inputs=json.loads(Path('.build/rt-credential-batches-20261020-01/runtime-inputs.json').read_text())
 build=[('-I'+inputs['sdk']+v[v.index('/kernel-source/')+len('/kernel-source'):]if v.startswith('-I')and'/kernel-source/'in v else inputs['authority_load']if v.endswith('/field_authority_load.o')else inputs['authority']if v.endswith('/field_authority.o')else v)for v in build]
 build[build.index('-o')+1]=str(w/'controller');build[build.index('-I/usr/lib/llvm-18/include')+1]=str(here.parents[0]/'ondemand_switch.cpp');run('controller-build',build)
 build=json.loads(gzip.decompress(Path('results/rt-page-reader-views-20261020-01/application-build-command.json.gz').read_bytes()))['argv']
 build[build.index('-o')+1]=str(w/'application');build += [str(here/'application.c'),'-Wl,--wrap=main'];run('application-build',build)
 run('reader-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static','-pthread',here/'reader.c','-Wl,--wrap=execv','-Wl,--wrap=main','-o',w/'reader'])
 run('probe-build',['clang-18','-O2','-g','-Wall','-Wextra','-Werror','-static',here/'probe.c','-o',w/'retirement-probe'])
for label in a.runs:
 plan=json.loads(gzip.decompress((a.base/label/'plan.json.gz').read_bytes()))
 plan['files']['controller']=str(w/'controller')
 plan['policy_oracle']='two overlapping process groups scan and sparsely read the same inode; immutable views select original or eager mmap/munmap; shared FIFO state is checked against separate native Linux'
 plan['files']['sqlite-app']=str(w/'application');plan['files']['sqlite3']=plan['files']['shared-test']=str(w/'reader');plan['files']['retirement-probe']=str(w/'retirement-probe')
 original=[json.loads(v)for v in Path(plan['sessions'][0]['commands']).read_text().splitlines()];commands=[];insertions=[]
 for i,command in enumerate(original):
  commands.append(command)
  if i==9:
   first=len(commands);names=['__x64_sys_mmap','__x64_sys_munmap']
   commands += [dict(op='link',functions=names,candidates={'__x64_sys_mmap':4,'__x64_sys_munmap':5},require_all=True),dict(op='retire',functions=names,candidates={'__x64_sys_mmap':6,'__x64_sys_munmap':5},keep_observer=True,expect_errno=-125),dict(op='status',lifetimes=True),dict(op='job_status'),dict(op='exec',argv=['/retirement-probe'],native_stdout='retirement-probe.csv',stdout='/output/retirement-probe-preserved.csv'),dict(op='link',functions=names,candidates={'__x64_sys_mmap':6,'__x64_sys_munmap':7},require_all=True),dict(op='exec',argv=['/retirement-probe'],native_stdout='retirement-probe.csv',stdout='/output/retirement-probe-reused.csv'),dict(op='unlink',functions=names,require_all=True),dict(op='commit')]
   insertions.append(dict(original_after=i,select_command=first,failed_command=first+1,status_command=first+2,job_command=first+3,probe_command=first+4,republish_command=first+5,reused_probe_command=first+6,unlink_command=first+7,commit_command=first+8))

 path=w/(label+'-commands.jsonl');path.write_text(''.join(json.dumps(v)+'\n'for v in commands));plan['sessions'][0]['commands']=str(path)
 plan['native']+='\n/retirement-probe > /output/retirement-probe.csv\n'
 plan['compare'] += [dict(native='retirement-probe.csv',compiled='retirement-probe-'+state+'.csv')for state in ['preserved','reused']]
 (r/(label+'-insertions.json.gz')).write_bytes(gzip.compress(json.dumps(insertions).encode()))
 (r/(label+'-commands.jsonl.gz')).write_bytes(gzip.compress(path.read_bytes()));path=w/(label+'-plan.json');path.write_text(json.dumps(plan,indent=2))
 run(label,['python3','tools/rt.py','run','--plan',path,'--work',a.guest_work.resolve()/label,'--out',r/label,'--guest-jobs','1'])
