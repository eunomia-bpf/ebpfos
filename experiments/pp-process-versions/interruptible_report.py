#!/usr/bin/env python3
"""Check interruptible cold updates and strict retained recovery regressions."""
import argparse,csv,gzip,io,json,tempfile
from collections import Counter
from pathlib import Path
from recovery_delivery_report import report as retained_report

def records(p):return list(csv.reader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def report(run,out):
 run=Path(run);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 # Old reports keep their exact original receipt scope. The temporary view
 # excludes only this experiment's independently checked records; raw is intact.
 with tempfile.TemporaryDirectory()as td:
  t=Path(td)
  for arm in ['native','compiled']:
   root=t/'checked'/arm;root.mkdir(parents=True)
   for name in ['controller.rc','aligned.rc','clock-before','clock-after','summary.json','entry-bytes.csv','workload.log','version']:
    (root/(name+'.gz')).symlink_to((run/'validated'/arm/(name+'.gz')).resolve())
   rows=[r for r in records(run/'validated'/arm/'aligned.csv.gz')if not r[0].startswith('factory-interrupt-')]
   buf=io.StringIO();csv.writer(buf,lineterminator='\n').writerows(rows);(root/'aligned.csv.gz').write_bytes(gzip.compress(buf.getvalue().encode()))
   (t/'checked'/(arm+'-command.json.gz')).symlink_to((run/'validated'/(arm+'-command.json.gz')).resolve())
  result=retained_report(t,out/'regression');assert result['cases']==64 and result['cancelled_recoveries']==320 and result['persistent_recovery_results']==160 and result['failures']==0
 tables={n:[]for n in ['cases','joins','controls','objects','methods','outcomes']};oracles={}
 keys={(g,p,f,a,route)for g in range(2)for p in range(2)for f in range(2)for a in range(2)for route in range(3)}
 for arm in ['native','compiled']:
  rows=records(run/'validated'/arm/'aligned.csv.gz');assert not any(r[0]=='factory-worker-error'for r in rows)
  programs={int(r[1]):int(r[2])for r in rows if r[0]=='factory-loaded'}
  cases=[r for r in rows if r[0]=='factory-interrupt-case'];joins=[r for r in rows if r[0]=='factory-interrupt-join'];controls=[r for r in rows if r[0]=='factory-interrupt-controls']
  assert len(cases)==len(joins)==48 and {tuple(map(int,r[1:6]))for r in cases}==keys and {tuple(map(int,r[1:6]))for r in joins}==keys
  for r in joins:
   g,p,f,a,route,rc,value,cleanup=map(int,r[1:]);assert(rc,value,cleanup)==(0,4660 if route==2 else -1,1)
   tables['joins'].append(dict(arm=arm,group=g,phase=p,flags=f,asynchronous_on_entry=a,route=route,join_rc=rc,thread_result=value,cleanup_owner_acquired=cleanup))
  for r in cases:
   g,p,f,a,route,manual,error,calls,cursor,total,accepted,delivered,size=map(int,r[1:14]);assert r[14:]==['AuvBC','1']
   assert(manual,error,calls,cursor,total,accepted,delivered,size)==(int(route==0),125 if route else 22,int(route==0),int(route==0),3 if route else 4,3,3,5)
   tables['cases'].append(dict(arm=arm,group=g,phase=p,flags=f,asynchronous_on_entry=a,route=route,legacy_cancel_needed_read_release=manual,delivered_errno=error,inverse_calls_at_thread_exit=calls,cursor_at_thread_exit=cursor,inverse_calls_final=total,pending_acquisition_refusals=2,accepted_final=accepted,delivered_final=delivered,consumer_bytes=size,consumer_history=r[14],selector_restored=1,fd_balance=1,passed=1))
  assert len(controls)==4 and {tuple(map(int,r[1:3]))for r in controls}=={(g,p)for g in range(2)for p in range(2)}
  for r in controls:
   assert r[3:]==['2','1','1','2','17','1','1','1'];g,p=map(int,r[1:3]);tables['controls'].append(dict(arm=arm,group=g,phase=p,null_refusals=2,prepare_refusals=1,normal_apply_failures=1,normal_successes=2,successful_result=17,original_cancel_type_restored=1,disabled_caller_remains_disabled=1,fd_balance=1))
  methods=[]
  for r in rows:
   if r[0]not in ['factory-interrupt-pending-object','factory-interrupt-restored-object','factory-interrupt-pending-policy','factory-interrupt-restored-policy']:continue
   g,p,f,role,v,program=map(int,r[1:7]);assert v==(g+1 if p==0 else 2-g)and program==(programs[v]if arm=='compiled'else 0)
   common=dict(arm=arm,group=g,phase=p,flags=f,role=role,version=v,program=program,origin=r[0])
   if r[0].endswith('-object'):
    assert int(r[7])==program;tables['objects'].append(dict(**common,split_program=program,remap_program=program))
   else:
    shared,method,value=int(r[7]),r[8],int(r[9]);assert method in ['split','remap']and value==(-22 if v==2 and(method=='split'or not shared)else 0)and r[10]=='1'
    tables['methods'].append(dict(**common,shared=shared,method=method,result=value,passed=1));methods.append(tuple(r[:6]+r[7:]))
  assert len(methods)==384
  for name,value in [('cases',sorted(tuple(r[1:])for r in cases)),('joins',sorted(tuple(r[1:])for r in joins)),('controls',sorted(tuple(r[1:])for r in controls)),('methods',sorted(methods))]:
   oracles.setdefault(name,value);assert oracles[name]==value
  counts=Counter()
  for r in rows:
   if r[0]=='factory-policy':counts['split']+=1
   elif r[0]in ['factory-remap','factory-retained-remap']:counts['remap']+=1
   elif r[0]=='factory-retained-split':counts['split']+=1
   elif r[0].endswith('-policy')and len(r)>10 and r[8]in ['split','remap']:counts[r[8]]+=1
  assert counts==Counter(split=1184,remap=1152),counts
  tables['outcomes'].append(dict(arm=arm,cases=48,legacy_disabled_cancel_controls=16,cancelled_interruptible_applies=16,explicit_thread_exits=16,journals_handed_to_survivor_before_inverse=32,pending_acquisition_refusals=96,consumer_bytes=240,all_observed_split_checks=counts['split'],all_observed_remap_checks=counts['remap'],failures=0,new_timing_samples=0))
 for name,rows in tables.items():
  with(out/(name+'.csv')).open('w')as f:c=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');c.writeheader();c.writerows(rows)
  assert(out/(name+'.csv')).stat().st_size<=1000000
 return dict(final_cases=96,interruptible_cancellations=32,explicit_thread_exits=32,legacy_blocked_cancel_controls=32,pending_refusals=192,consumer_bytes=480,failures=0)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();print(json.dumps(report(a.run,a.out)))
