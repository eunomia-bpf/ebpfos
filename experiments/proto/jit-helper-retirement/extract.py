#!/usr/bin/env python3
"""Extract observed stock JIT block release, caller lifetime and admission."""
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
 cases=[];summary=[];admissions=[];attempts=[];functional={};retirements=[]
 for mode in ('native','compiled'):
  raw=a.run/mode;records=rows(raw/'cases.csv.gz')
  assert read(raw/'insmod.rc.gz').strip()==read(raw/'control.rc.gz').strip()=='0'
  verdict=rows(raw/'verdict.csv.gz');assert len(verdict)==1 and all(int(v)==0 for v in verdict[0].values())
  assert len(records)==32
  frees=rows(raw/'retirement.csv.gz');assert len(frees)==32
  by_case={(r['policy'],r['trial']):r for r in frees};assert len(by_case)==32
  attempts.append(dict(run=a.run.name,mode=mode,controller_rc=0,cases=32,errors=0,base_recursion_misses=verdict[0]['base_recursion_misses']))
  for policy in ('active_helper','after_return'):
   selected=[r for r in records if r['policy']==policy];assert len(selected)==16
   for trial,r in enumerate(selected):
    v={k:int(x) for k,x in r.items() if k not in ('mode','policy')}
    assert v['trial']==trial and v['close_before_release']==(policy=='active_helper')
    assert v['caller_done_at_close']==(policy=='after_return')
    assert v['first_generation']==1 and v['second_generation']==(policy=='after_return')
    assert v['post_first_generation']==v['post_second_generation']==0
    assert v['calls']==v['post_calls']==1 and v['helper_calls']==v['post_helper_calls']==2
    assert all(v[k]==0 for k in ('local_errors','helper_errors','timeouts','close_error','errors'))
    assert v['close_ns']>0
    assert v['id_after_close']==(0 if mode=='compiled' else -2)
    assert v['id_before_release']==(0 if mode=='compiled' and policy=='active_helper' else -2)
    observed=by_case[(policy,str(trial))];f={k:int(v) for k,v in observed.items() if k not in ('mode','policy')}
    assert f['hold_ms']==(1,5,20,50)[trial%4]
    assert all(f[k]==0 for k in ('entered_before_release','entered_before_caller_return','missed','free_timeout','errors'))
    assert f['caller_return_ns']>0
    if policy=='active_helper':assert f['pre_entered']==f['pre_returned']==f['pre_caller_return_ns']==0
    else:assert f['pre_caller_return_ns']==f['caller_return_ns']
    if mode=='compiled':
     assert f['code'] and f['entered']==f['returned']==1 and f['block_bytes']==1024
     assert f['free_return_ns']>=f['free_enter_ns']>=f['caller_return_ns']
     start=f['free_enter_ns']-f['caller_return_ns'];end=f['free_return_ns']-f['caller_return_ns'];duration=f['free_return_ns']-f['free_enter_ns']
    else:
     assert f['code']==f['entered']==f['returned']==f['free_enter_ns']==f['free_return_ns']==f['block_bytes']==0
     start=end=duration=''
    retirements.append(dict(run=a.run.name,mode=mode,policy=policy,trial=trial,hold_ms=f['hold_ms'],pre_free_entered=f['pre_entered'],pre_free_returned=f['pre_returned'],free_entered=f['entered'],free_returned=f['returned'],entered_before_release=f['entered_before_release'],entered_before_caller_return=f['entered_before_caller_return'],free_start_after_caller_ns=start,free_end_after_caller_ns=end,free_duration_ns=duration,block_bytes=f['block_bytes'],probe_misses=f['missed'],free_timeout=f['free_timeout'],errors=f['errors']))
   selected_frees=[r for r in frees if r['policy']==policy]
   summary.append(dict(run=a.run.name,mode=mode,policy=policy,changes=16,outer_calls=32,helper_calls=64,close_before_release=sum(int(r['close_before_release']) for r in selected),id_absent_before_release=sum(r['id_before_release']=='0' for r in selected),free_before_release=sum(int(r['entered_before_release']) for r in selected_frees),free_before_caller_return=sum(int(r['entered_before_caller_return']) for r in selected_frees),completed_free_observed=sum(int(r['returned']) for r in selected_frees),free_seen_at_hold_end=sum(int(r['pre_returned']) for r in selected_frees),block_bytes=1024 if mode=='compiled' else '',mixed_outer_calls=sum(r['first_generation']!=r['second_generation'] for r in selected),post_base_calls=16,local_errors=0,helper_errors=0,timeouts=0,probe_misses=0,errors=0))
  for r in records:cases.append(dict(run=a.run.name,**r))
  functional[mode]=[{k:v for k,v in r.items() if k not in ('mode','id_before_release','id_after_close','close_ns')} for r in records]
  for path in sorted(raw.glob('*-admission.csv.gz')):
   program=path.name.removesuffix('-admission.csv.gz');adm=rows(path);assert len(adm)==1 and adm[0]['error']=='0'
   log=read(raw/(program+'-verifier.log.gz'))
   m=re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)',log);assert m and m[2]=='1000000'
   size=rows(raw/(program+'-program.csv.gz'));assert len(size)==1
   admissions.append(dict(run=a.run.name,program=program,error=0,processed=m[1],work_limit=m[2],total_states=m[3],peak_states=m[4],**size[0]))
 assert functional['native']==functional['compiled']
 assert len(admissions)==33
 ext=[r for r in admissions if r['program'].startswith('extension-')]
 assert len(ext)==32 and len({tuple(r[k] for k in ('processed','total_states','peak_states','instructions','jit_bytes','functions')) for r in ext})==1
 for name,data in [('cases.csv',cases),('summary.csv',summary),('admission.csv',admissions),('attempts.csv',attempts),('retirement.csv',retirements)]:write(a.out,name,data)
 print('Functional matrices match; all 32 JIT frees follow caller return; 33 unchanged-budget admissions retained.')
if __name__=='__main__':main()
