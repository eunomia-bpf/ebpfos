#!/usr/bin/env python3
"""Extract actual two-helper publication failures and separate functional cases."""
import argparse,csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(p):return gzip.decompress(p.read_bytes()).decode()
def rows(p):return list(csv.DictReader(io.StringIO(read(p))))
def write(out,name,data):
 with (out/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args()
 cases=[];bindings=[];summary=[];admissions=[];attempts=[];functional={}
 for mode in ('native','compiled'):
  raw=a.run/mode;records=rows(raw/'cases.csv.gz');links=rows(raw/'bindings.csv.gz')
  assert read(raw/'insmod.rc.gz').strip()==read(raw/'control.rc.gz').strip()=='0'
  verdict=rows(raw/'verdict.csv.gz');assert len(verdict)==1 and all(int(v)==0 for v in verdict[0].values())
  assert len(records)==144 and len(links)==32
  for policy in ('call_during_partial','hold_entries'):
   selected=[r for r in records if r['policy']==policy];selected_links=[r for r in links if r['policy']==policy]
   phases=['before']+(['partial'] if policy=='call_during_partial' else [])+['after_rollback','after_success','after_final_close']
   assert len(selected)==16*len(phases) and len(selected_links)==16
   for trial in range(16):
    rs=[r for r in selected if int(r['trial'])==trial];assert [r['phase'] for r in rs]==phases
    new_a=new_b=0
    for call,r in enumerate(rs,1):
     ga,gb={'before':(0,0),'partial':(1,0),'after_rollback':(0,0),'after_success':(1,1),'after_final_close':(0,0)}[r['phase']]
     new_a+=ga;new_b+=gb
     assert r['mode']==mode and int(r['first_generation'])==ga and int(r['second_generation'])==gb
     assert int(r['new_a'])==new_a and int(r['new_b'])==new_b
     assert int(r['calls'])==call and int(r['helper_calls'])==2*call and r['local_errors']==r['errors']=='0'
    link=selected_links[trial];assert int(link['trial'])==trial and link['mode']==mode
    for k,v in link.items():
     if k not in ('mode','policy','trial'):
      expected=('-16' if k=='candidate_b_rejected' else '0') if mode=='compiled' else ''
      assert v==expected
   rollback=[r for r in selected if r['phase']=='after_rollback']
   final=[r for r in selected if r['phase']=='after_final_close']
   summary.append(dict(run=a.run.name,mode=mode,policy=policy,trials=16,outer_calls=len(selected),helper_calls=2*len(selected),second_attach_ebusy=16 if mode=='compiled' else '',mixed_calls=sum(r['first_generation']!=r['second_generation'] for r in selected),rollback_restores_bindings=sum(r['first_generation']==r['second_generation']=='0' for r in rollback),rollback_retains_new_a=sum(int(r['new_a']) for r in rollback),rollback_retains_new_b=sum(int(r['new_b']) for r in rollback),successful_new_calls=sum(r['phase']=='after_success' and r['first_generation']==r['second_generation']=='1' for r in selected),final_new_a=sum(int(r['new_a']) for r in final),final_new_b=sum(int(r['new_b']) for r in final),errors=0))
  cases.extend(dict(run=a.run.name,**r) for r in records);bindings.extend(dict(run=a.run.name,**r) for r in links)
  functional[mode]=[{k:v for k,v in r.items() if k!='mode'} for r in records]
  attempts.append(dict(run=a.run.name,mode=mode,insmod_rc=0,controller_rc=0,outer_calls=144,helper_calls=288,errors=0,base_recursion_misses=0 if mode=='compiled' else ''))
 assert functional['native']==functional['compiled']
 raw=a.run/'compiled'
 for path in sorted(raw.glob('*-admission.csv.gz')):
  program=path.name.removesuffix('-admission.csv.gz');adm=rows(path);assert len(adm)==1 and adm[0]['error']=='0'
  log=read(raw/(program+'-verifier.log.gz'))
  m=re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)',log);assert m and m[2]=='1000000'
  size=rows(raw/(program+'-program.csv.gz'));assert len(size)==1
  admissions.append(dict(run=a.run.name,program=program,error=0,processed=m[1],work_limit=m[2],total_states=m[3],peak_states=m[4],**size[0]))
 assert len(admissions)==97
 for prefix in ('a-','b-','incumbent-'):
  selected=[r for r in admissions if r['program'].startswith(prefix)];assert len(selected)==32
  assert len({tuple(r[k] for k in ('processed','total_states','peak_states','instructions','jit_bytes','functions')) for r in selected})==1
 assert read(raw/'control.log.gz').count('failed to attach to freplace: -EBUSY')==32
 for name,data in [('cases.csv',cases),('bindings.csv',bindings),('summary.csv',summary),('admission.csv',admissions),('attempts.csv',attempts)]:write(a.out,name,data)
 print('288 native/compiled functional rows match; 32 actual second-link rejections; 97 unchanged-budget admissions.')
if __name__=='__main__':main()
