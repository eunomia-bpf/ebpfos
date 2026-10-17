#!/usr/bin/env python3
"""Check effect/result prefix publication and its unsafe split-publication control."""
import argparse,csv,gzip,io,json,tempfile
from collections import Counter
from pathlib import Path
from effect_commit_report import report as retained_report

def records(p):return list(csv.reader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def report(run,out):
 run=Path(run);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 # Retained readers keep their strict original scopes. The temporary view
 # omits only the new family, checked below; the actual raw receipts are intact.
 with tempfile.TemporaryDirectory()as td:
  t=Path(td)
  for arm in ['native','compiled']:
   root=t/'validated'/arm;root.mkdir(parents=True)
   for name in ['controller.rc','aligned.rc','clock-before','clock-after','summary.json','entry-bytes.csv','workload.log','version']:
    (root/(name+'.gz')).symlink_to((run/'validated'/arm/(name+'.gz')).resolve())
   rows=[r for r in records(run/'validated'/arm/'aligned.csv.gz')if not r[0].startswith('factory-prefix-')]
   buf=io.StringIO();csv.writer(buf,lineterminator='\n').writerows(rows);(root/'aligned.csv.gz').write_bytes(gzip.compress(buf.getvalue().encode()))
   (t/'validated'/(arm+'-command.json.gz')).symlink_to((run/'validated'/(arm+'-command.json.gz')).resolve())
  retained=retained_report(t,out/'regression');assert retained['cases']==64 and retained['unexpected_failures']==0
 tables={n:[]for n in ['cases','controls','objects','methods','outcomes']};oracles={}
 keys={(g,p,f,a,protected)for g in range(2)for p in range(2)for f in range(2)for a in range(2)for protected in range(2)}
 for arm in ['native','compiled']:
  rows=records(run/'validated'/arm/'aligned.csv.gz');assert not any(r[0]=='factory-worker-error'for r in rows)
  programs={int(r[1]):int(r[2])for r in rows if r[0]=='factory-loaded'}
  cases=[r for r in rows if r[0]=='factory-prefix-case'];controls=[r for r in rows if r[0]=='factory-prefix-controls']
  assert len(cases)==32 and {tuple(map(int,r[1:6]))for r in cases}==keys
  for r in cases:
   g,p,f,a,protected,value,error,projected,size=map(int,r[1:10]);history=r[10]
   assert(value,error,projected,size,history)==((2,0,3,5,'AuvBC')if protected else(1,0,2,6,'AuvBCC'))
   assert r[11:]==['3','3','3','1']
   tables['cases'].append(dict(arm=arm,group=g,phase=p,flags=f,asynchronous_on_entry=a,protected_result=protected,completed_attempts=value,last_receipt_errno=error,projected_before_replay=projected,consumer_bytes=size,consumer_history=history,duplicate_bytes=0 if protected else 1,inverse_calls=3,accepted_final=3,delivered_final=3,selector_restored=1,fd_balance=1,expected_outcome=1))
  assert len(controls)==4 and {tuple(map(int,r[1:3]))for r in controls}=={(g,p)for g in range(2)for p in range(2)}
  for r in controls:
   assert r[3:]==['3','2','2','1099511627776','1'];g,p=map(int,r[1:3]);tables['controls'].append(dict(arm=arm,group=g,phase=p,invalid_ledger_refusals=3,capacity_refusals=2,recorded_attempts=2,negative_result_errno_retained=1,positive_result=1099511627776,positive_errno_recorded_as_zero=1))
  methods=[]
  for r in rows:
   if r[0]not in ['factory-prefix-pending-object','factory-prefix-restored-object','factory-prefix-pending-policy','factory-prefix-restored-policy']:continue
   g,p,f,role,v,program=map(int,r[1:7]);assert v==(g+1 if p==0 else 2-g)and program==(programs[v]if arm=='compiled'else 0)
   common=dict(arm=arm,group=g,phase=p,flags=f,role=role,version=v,program=program,origin=r[0])
   if r[0].endswith('-object'):
    assert int(r[7])==program;tables['objects'].append(dict(**common,split_program=program,remap_program=program))
   else:
    shared,method,value=int(r[7]),r[8],int(r[9]);assert method in ['split','remap']and value==(-22 if v==2 and(method=='split'or not shared)else 0)and r[10]=='1'
    tables['methods'].append(dict(**common,shared=shared,method=method,result=value,passed=1));methods.append(tuple(r[:6]+r[7:]))
  assert len(methods)==256
  for name,value in [('cases',sorted(tuple(r[1:])for r in cases)),('controls',sorted(tuple(r[1:])for r in controls)),('methods',sorted(methods))]:
   oracles.setdefault(name,value);assert oracles[name]==value
  counts=Counter()
  for r in rows:
   if r[0]=='factory-policy':counts['split']+=1
   elif r[0]in ['factory-remap','factory-retained-remap']:counts['remap']+=1
   elif r[0]=='factory-retained-split':counts['split']+=1
   elif r[0].endswith('-policy')and len(r)>10 and r[8]in ['split','remap']:counts[r[8]]+=1
  assert counts==Counter(split=1440,remap=1408),counts
  tables['outcomes'].append(dict(arm=arm,cases=32,protected=16,unsafe_replay_controls=16,protected_history_bytes=80,control_history_bytes=96,control_duplicate_bytes=16,pending_acquisition_refusals=32,all_observed_split_checks=counts['split'],all_observed_remap_checks=counts['remap'],unexpected_failures=0,new_timing_samples=0))
 for name,rows in tables.items():
  with(out/(name+'.csv')).open('w')as f:c=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');c.writeheader();c.writerows(rows)
  assert(out/(name+'.csv')).stat().st_size<=1000000
 return dict(cases=64,protected=32,unsafe_replay_controls=32,protected_history_bytes=160,control_history_bytes=192,control_duplicate_bytes=32,unexpected_failures=0)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();print(json.dumps(report(a.run,a.out)))
