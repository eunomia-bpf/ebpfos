#!/usr/bin/env python3
"""Extract guest evidence, retaining refused and interrupted attempts."""
import csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def read(p):return gzip.decompress(p.read_bytes()).decode()
def rows(p):return list(csv.DictReader(io.StringIO(read(p)))) if p.exists() else []
def write(name,data):
 with (HERE/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
def main():
 attempts=[];cases=[];admissions=[];publications=[];summary=[]
 for number in (1,2,3,4):
  run=f'proto-active-helper-rebind-20261011-{number:02d}';raw=ROOT/'results'/run
  for mode in ('native','compiled'):
   rc=raw/mode/'control.rc.gz';records=rows(raw/mode/'cases.csv.gz')
   attempts.append(dict(run=run,mode=mode,guest_ran=int(rc.exists()),controller_rc=read(rc).strip() if rc.exists() else '',cases=len(records),setup=('nonzero_scalar_return' if number==1 else 'zero_return_shared_result'),outcome=({1:'extension_return_rejected',2:'compatibility_reattach_failed',3:'header_archive_missing',4:'complete'}[number] if mode=='compiled' or number==3 else 'complete')))
   for r in records:cases.append(dict(run=run,**r))
   for program in ('base','extension'):
    adm=rows(raw/mode/(program+'-admission.csv.gz'))
    if not adm:continue
    log=read(raw/mode/(program+'-verifier.log.gz'))
    match=re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)',log)
    assert match,(run,program)
    size=rows(raw/mode/(program+'-program.csv.gz'))
    admissions.append(dict(run=run,program=program,error=adm[0]['error'],processed=match[1],work_limit=match[2],total_states=match[3],peak_states=match[4],instructions=size[0]['instructions'] if size else '',jit_bytes=size[0]['jit_bytes'] if size else '',functions=size[0]['functions'] if size else ''))
   for operation,r in enumerate(rows(raw/mode/'publication.csv.gz')):publications.append(dict(run=run,mode=mode,operation=operation,**r))
   if number!=4:continue
   assert read(rc).strip()=='0' and len(records)==32
   verdict=rows(raw/mode/'verdict.csv.gz');assert len(verdict)==1 and all(int(v)==0 for v in verdict[0].values())
   assert len(rows(raw/mode/'publication.csv.gz'))==34
   for policy in ('active_caller','after_return'):
    selected=[r for r in records if r['policy']==policy];assert len(selected)==16
    for trial,r in enumerate(selected):
     v={k:int(x) for k,x in r.items() if k not in ('mode','policy')}
     assert v['trial']==trial and v['old_generation']==trial%2 and v['new_generation']==1-trial%2
     assert v['first_generation']==v['old_generation']
     assert v['second_generation']==v['new_generation' if policy=='active_caller' else 'old_generation']
     assert v['post_first_generation']==v['post_second_generation']==v['new_generation']
     assert v['calls']==v['post_calls']==1
     assert v['local_errors']==v['timeouts']==v['errors']==0
    summary.append(dict(run=run,mode=mode,policy=policy,patches=16,outer_calls=32,helper_calls=64,mixed_outer_calls=sum(r['first_generation']!=r['second_generation'] for r in selected),post_new_calls=16,local_errors=0,timeouts=0,errors=0))
 final=[r for r in cases if r['run'].endswith('-04')]
 native=[{k:v for k,v in r.items() if k!='mode'} for r in final if r['mode']=='native']
 compiled=[{k:v for k,v in r.items() if k!='mode'} for r in final if r['mode']=='compiled']
 assert native==compiled
 assert all(int(r['error'])==0 for r in publications)
 assert all(r['work_limit']=='1000000' for r in admissions)
 for name,data in [('attempts.csv',attempts),('cases.csv',cases),('admission.csv',admissions),('publication.csv',publications),('summary.csv',summary)]:write(name,data)
 print('Final native/compiled matrices match; failures and partial rows retained.')
if __name__=='__main__':main()
