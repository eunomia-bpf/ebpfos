#!/usr/bin/env python3
"""Read cancelled recovery attempts and their actual aliased-state receipts."""
import argparse,csv,gzip,io,json
from collections import Counter
from pathlib import Path
from update_delivery_report import report as retained_report

def report(run,out):
 run=Path(run);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 retained=retained_report(run,out/'regression',stages=['checked'])
 assert retained==dict(final_cases=96,final_successful_objects_delivered=32,legacy_objects_unclaimed_before_manual_reap=0,final_persistent_outcomes=160,pending_gate_errors_delivered=48,partial_inverse_errors_delivered=16,failures=0)
 tables={n:[]for n in ['attempts','cases','objects','methods','outcomes']};oracles={}
 for arm in ['native','compiled']:
  rows=list(csv.reader(io.StringIO(gzip.decompress((run/'checked'/arm/'aligned.csv.gz').read_bytes()).decode())))
  programs={int(r[1]):int(r[2])for r in rows if r[0]=='factory-loaded'}
  attempts=[r for r in rows if r[0]=='factory-recovery-delivery'];cases=[r for r in rows if r[0]=='factory-recovery-complete']
  assert len(attempts)==160 and len(cases)==32
  keys={(g,p,f,a,d)for g in range(2)for p in range(2)for f in range(2)for a in range(2)for d in range(2)}
  assert {tuple(map(int,r[1:6]))for r in cases}==keys
  assert {tuple(map(int,r[1:7]))for r in attempts}=={k+(s,)for k in keys for s in range(1,6)}
  for r in attempts:
   g,p,f,a,d,s,value,error,calls,cursor,layout,selector,inverse,passed=map(int,r[1:])
   want=22 if s==1 else 34 if s==2 else 9 if s==3 else 0
   assert(value,error)==((-1 if s<4 else 0,want)if d else(-1,115))
   assert(calls,cursor,layout,selector,inverse,passed)==(2 if s==1 else 3 if s==2 else 4,1 if s==1 else 2,2 if s<3 else 1,int(s<4),int(s<3),1)
   tables['attempts'].append(dict(arm=arm,group=g,phase=p,flags=f,asynchronous=a,delivered_api=d,attempt=s,value=value,errno=error,inverse_calls=calls,inverse_cursor=cursor,active_layout=layout,selector_pending=selector,inverse_pending=inverse,cleanup_reacquired_owner=1,passed=passed))
  for r in cases:
   g,p,f,a,d=map(int,r[1:6]);assert r[6:]==['5','4','3','3','5','AuvBC','1']
   tables['cases'].append(dict(arm=arm,group=g,phase=p,flags=f,asynchronous=a,delivered_api=d,cancelled_recoveries=5,inverse_calls=4,accepted_final=3,delivered_final=3,consumer_bytes=5,consumer_history='AuvBC',selector_restored=1,fd_balance=1,passed=1))
  methods=[]
  for r in rows:
   if r[0]not in ['factory-recovery-existing-object','factory-recovery-fresh-object','factory-recovery-existing-policy','factory-recovery-fresh-policy']:continue
   g,p,f,role,v,program=map(int,r[1:7]);assert v==(g+1 if p==0 else 2-g)and program==(programs[v]if arm=='compiled'else 0)
   common=dict(arm=arm,group=g,phase=p,flags=f,role=role,version=v,program=program,origin=r[0])
   if r[0].endswith('-object'):
    assert int(r[7])==program;tables['objects'].append(dict(**common,split_program=program,remap_program=program))
   else:
    shared,method,actual=int(r[7]),r[8],int(r[9]);assert method in ['split','remap']and actual==(-22 if v==2 and(method=='split'or not shared)else 0)and r[10]=='1'
    tables['methods'].append(dict(**common,shared=shared,method=method,result=actual,passed=1));methods.append(tuple(r[:6]+r[7:]))
  assert len(methods)==768
  for name,value in [('attempts',sorted(tuple(r[1:])for r in attempts)),('cases',sorted(tuple(r[1:])for r in cases)),('methods',sorted(methods))]:
   oracles.setdefault(name,value);assert oracles[name]==value
  counts=Counter()
  for r in rows:
   if r[0]=='factory-policy':counts['split']+=1
   elif r[0]in ['factory-remap','factory-retained-remap']:counts['remap']+=1
   elif r[0]=='factory-retained-split':counts['split']+=1
   elif r[0].endswith('-policy')and len(r)>10 and r[8]in ['split','remap']:counts[r[8]]+=1
  assert counts==Counter(split=992,remap=960),counts
  tables['outcomes'].append(dict(arm=arm,cases=32,cancelled_recoveries=160,return_only_attempts_without_delivery=80,persistent_error_results=48,persistent_success_results=32,all_observed_split_checks=counts['split'],all_observed_remap_checks=counts['remap'],consumer_bytes=160,null_sink_refusals=32,failures=0,new_timing_samples=0))
 for name,rows in tables.items():
  with(out/(name+'.csv')).open('w')as f:c=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');c.writeheader();c.writerows(rows)
  assert(out/(name+'.csv')).stat().st_size<=1000000
 return dict(cases=64,cancelled_recoveries=320,persistent_recovery_results=160,errors=96,successes=64,legacy_attempts_without_delivery=160,consumer_bytes=320,failures=0)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();print(json.dumps(report(a.run,a.out)))
