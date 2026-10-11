#!/usr/bin/env python3
"""Extract the forced gate-read/permit race and actual compiled helper versions."""
import argparse,csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
CLOSED=1<<63
def read(p):return gzip.decompress(p.read_bytes()).decode()
def rows(p):return list(csv.DictReader(io.StringIO(read(p))))
def write(out,name,data):
 with (out/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args()
 cases=[];stages=[];bindings=[];summary=[];admissions=[];attempts=[];functional={};stage_functional={}
 for mode in ('native','compiled'):
  raw=a.run/mode;records=rows(raw/'cases.csv.gz');observations=rows(raw/'stages.csv.gz');links=rows(raw/'bindings.csv.gz')
  assert read(raw/'insmod.rc.gz').strip()==read(raw/'control.rc.gz').strip()=='0'
  verdict=rows(raw/'verdict.csv.gz');assert len(verdict)==1 and all(int(v)==0 for v in verdict[0].values())
  assert len(records)==len(links)==48 and len(observations)==224
  for policy_index,policy in enumerate(('unchanged_open','kept_closed','closed_then_reopened')):
   selected=[r for r in records if r['policy']==policy];assert len(selected)==16
   selected_links=[r for r in links if r['policy']==policy];assert len(selected_links)==16
   admitted=int(policy_index!=1);generation=int(policy_index==2);closed=CLOSED if policy_index==1 else 0
   post_generation=int(policy_index!=0);new_count=(0,1,2)[policy_index]
   for trial,r in enumerate(selected):
    assert r['mode']==mode and int(r['trial'])==trial
    values={'seen_gate':0,'gate_before_release':closed,'active_before_release':0,'caller_done_before_release':0,'cas_observed':closed,'old_attempts':1,'old_admitted':admitted,'old_calls':admitted,'old_helper_calls':2*admitted,'old_denied_closed':0,'old_denied_contended':1-admitted,'old_a_generation':generation if admitted else (1<<64)-1,'old_b_generation':generation if admitted else (1<<64)-1,'old_new_a':generation,'old_new_b':generation,'post_a_generation':post_generation,'post_b_generation':post_generation,'final_attempts':2,'final_admitted':1+admitted,'final_calls':1+admitted,'final_helper_calls':2*(1+admitted),'final_new_a':new_count,'final_new_b':new_count,'final_denied_closed':0,'final_denied_contended':1-admitted,'final_cas_attempts':2,'final_close_calls':post_generation,'final_open_calls':post_generation,'final_open_errors':0,'final_gate':0,'local_errors':0,'timeouts':0,'errors':0}
    for k,v in values.items():assert int(r[k])==v,(mode,policy,trial,k,r[k],v)
    link=selected_links[trial];assert int(link['trial'])==trial and link['mode']==mode
    for k,v in link.items():
     if k not in ('mode','policy','trial'):assert v==('0' if mode=='compiled' and policy_index else '')
    ss=[s for s in observations if s['policy']==policy and int(s['trial'])==trial]
    phases=['read_before_permit']+(['closed_before_publication'] if policy_index else [])+['before_cas_release','after_cas_attempt','fresh_entry']
    assert [s['phase'] for s in ss]==phases
    for s in ss:
     phase=s['phase'];before=phase not in ('after_cas_attempt','fresh_entry');fresh=phase=='fresh_entry'
     gate=CLOSED if phase=='closed_before_publication' or (policy_index==1 and phase in ('before_cas_release','after_cas_attempt')) else 0
     cas_count=0 if before else 2 if fresh else 1
     admits=0 if before else 1+admitted if fresh else admitted
     opens=int(policy_index!=0) if fresh else int(policy_index==2 and phase in ('before_cas_release','after_cas_attempt'))
     closes=int(policy_index!=0 and phase!='read_before_permit')
     new=0 if before else new_count if fresh else generation
     denied=0 if before else 1-admitted
     v={'gate':gate,'seen_gate':0,'cas_observed':closed if phase=='after_cas_attempt' else 0,'cas_attempts':cas_count,'attempts':2 if fresh else 1,'admitted':admits,'calls':admits,'helper_calls':2*admits,'new_a':new,'new_b':new,'denied_closed':0,'denied_contended':denied,'close_calls':closes,'open_calls':opens,'open_errors':0,'local_errors':0,'timeouts':0}
     assert s['mode']==mode
     for k,n in v.items():assert int(s[k])==n,(mode,policy,trial,phase,k,s[k],n)
   summary.append(dict(run=a.run.name,mode=mode,policy=policy,trials=16,waiting_permits_acquired=sum(int(r['old_admitted']) for r in selected),waiting_cas_rejected=sum(int(r['old_denied_contended']) for r in selected),waiting_original_calls=sum(int(r['old_admitted']) and r['old_a_generation']==r['old_b_generation']=='0' for r in selected),waiting_new_calls=sum(int(r['old_admitted']) and r['old_a_generation']==r['old_b_generation']=='1' for r in selected),active_before_release=0,entry_attempts=32,completed_calls=sum(int(r['final_calls']) for r in selected),helper_calls=sum(int(r['final_helper_calls']) for r in selected),fresh_entry_calls=16,successful_candidate_links=32 if mode=='compiled' and policy_index else '',local_errors=0,timeouts=0,errors=0))
  # Name the earlier attempt by its timing, and leave generations blank when no helper ran.
  for r in records:
   normalized={('waiting_'+k.removeprefix('old_') if k.startswith('old_') else k):v for k,v in r.items()}
   if r['old_admitted']=='0':normalized['waiting_a_generation']=normalized['waiting_b_generation']=''
   cases.append(dict(run=a.run.name,**normalized))
  stages.extend(dict(run=a.run.name,**r) for r in observations);bindings.extend(dict(run=a.run.name,**r) for r in links)
  functional[mode]=[{k:v for k,v in r.items() if k!='mode'} for r in records]
  stage_functional[mode]=[{k:v for k,v in r.items() if k!='mode'} for r in observations]
  attempts.append(dict(run=a.run.name,mode=mode,insmod_rc=0,controller_rc=0,trials=48,entry_attempts=96,completed_calls=80,helper_calls=160,cas_rejections=16,base_recursion_misses=0 if mode=='compiled' else '',execution_errors=0))
 assert functional['native']==functional['compiled'] and stage_functional['native']==stage_functional['compiled']
 raw=a.run/'compiled'
 for path in sorted(raw.glob('*-admission.csv.gz')):
  program=path.name.removesuffix('-admission.csv.gz');adm=rows(path);assert len(adm)==1 and adm[0]['error']=='0'
  log=read(raw/(program+'-verifier.log.gz'))
  m=re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)',log);assert m and m[2]=='1000000'
  size=rows(raw/(program+'-program.csv.gz'));assert len(size)==1
  admissions.append(dict(run=a.run.name,program=program,error=0,processed=m[1],work_limit=m[2],total_states=m[3],peak_states=m[4],**size[0]))
 assert len(admissions)==97
 for prefix in ('a-','b-'):
  selected=[r for r in admissions if r['program'].startswith(prefix)];assert len(selected)==48
  assert len({tuple(r[k] for k in ('processed','total_states','peak_states','instructions','jit_bytes','functions')) for r in selected})==1
 for name,data in [('cases.csv',cases),('stages.csv',stages),('bindings.csv',bindings),('summary.csv',summary),('admission.csv',admissions),('attempts.csv',attempts)]:write(a.out,name,data)
 print('96 cases / 448 stages match; held closure rejects, reopening admits new/new; 97 unchanged-budget admissions.')
if __name__=='__main__':main()
