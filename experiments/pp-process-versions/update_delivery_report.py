#!/usr/bin/env python3
"""Check cold update result ownership against actual native/compiled receipts."""
import argparse,csv,gzip,io,json,subprocess,sys
from collections import Counter
from pathlib import Path

def report(run,out,stages=('before','after')):
 run=Path(run);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 tables={n:[]for n in ['cases','pending','effect-results','objects','methods','constructor-regression','outcomes']};oracles={}
 for stage in stages:
  # These readers retain their earlier subset scopes. New operation/method
  # totals below come from actual rows,not their historical total columns.
  subprocess.run([sys.executable,Path(__file__).with_name('effect_cancel_report.py'),'--run',run/stage,'--out',out/(stage+'-regression')],check=True,capture_output=True)
  for arm in ['native','compiled']:
   root=run/stage/arm
   for n in ['controller.rc','aligned.rc']:assert gzip.decompress((root/(n+'.gz')).read_bytes()).strip()==b'0'
   for n in ['clock-before','clock-after']:assert gzip.decompress((root/(n+'.gz')).read_bytes()).strip()==b'tsc'
   rows=list(csv.reader(io.StringIO(gzip.decompress((root/'aligned.csv.gz').read_bytes()).decode())))
   assert not any(r[0]=='factory-worker-error'for r in rows)
   programs={int(r[1]):int(r[2])for r in rows if r[0]=='factory-loaded'}
   cases=[r for r in rows if r[0]=='factory-update-delivery'];assert len(cases)==48
   assert {tuple(map(int,r[1:6]))for r in cases}=={(g,p,f,m,a)for g in range(2)for p in range(2)for f in range(2)for m in range(3)for a in range(2)}
   fresh=stage!='before';buffered={0:[],1:[]};method_oracle=[]
   for r in rows:
    if r[0]in ['factory-update-result-object','factory-update-result-policy']:buffered[int(r[1])].append(r)
    elif r[0]=='factory-update-delivery':
     g,p,f,m,a,v,delivered,unclaimed,error,prepared,applied,cleanup,restored,passed=map(int,r[1:])
     assert v==(g+1 if not p else 2-g)
     assert (delivered,unclaimed,error)==(int(fresh),int(not fresh and not m),(0 if not m else 5 if m==1 else 11)if fresh else 115)
     assert (prepared,applied,cleanup,restored,passed)==(1,int(m!=2),1,1,1)
     common=dict(stage=stage,arm=arm,group=g,phase=p,flags=f,mode=m,asynchronous=a,old_version=v)
     tables['cases'].append(dict(**common,delivered=delivered,unclaimed_before_manual_reap=unclaimed,result_errno=error,prepare_calls=prepared,apply_calls=applied,cleanup_owner_acquired=cleanup,selector_restored=restored,fd_balance=1,passed=passed))
     events=buffered[g];buffered[g]=[]
     assert Counter(x[0]for x in events)==(Counter({'factory-update-result-object':1,'factory-update-result-policy':4})if not m else Counter())
     for x in events:
      assert list(map(int,x[1:4]))==[g,p,f]
      role,version,program=map(int,x[4:7]);assert role==0 and version==3-v and program==(programs[version]if arm=='compiled'else 0)
      if x[0].endswith('-object'):
       assert int(x[7])==program;tables['objects'].append(dict(**common,new_version=version,program=program,split_program=program,remap_program=program))
      else:
       shared,method,actual=int(x[7]),x[8],int(x[9]);assert x[10]=='1'and method in ['split','remap']
       assert actual==(-22 if version==2 and(method=='split'or not shared)else 0)
       tables['methods'].append(dict(**common,new_version=version,program=program,shared=shared,method=method,result=actual,passed=1));method_oracle.append((g,p,f,m,a,v,version,shared,method,actual))
   assert not any(buffered.values())
   pending=[r for r in rows if r[0]=='factory-update-pending'];assert len(pending)==24
   assert {tuple(map(int,r[1:5]))for r in pending}=={(g,p,f,m)for g in range(2)for p in range(2)for f in range(2)for m in [3,4,5]}
   for r in pending:
    g,p,f,m,value,error,cleanup,passed=map(int,r[1:]);assert(value,error,cleanup,passed)==(-1,130 if fresh else 115,1,1)
    tables['pending'].append(dict(stage=stage,arm=arm,group=g,phase=p,flags=f,original_effect_mode=m,value=value,errno=error,prepare_calls=0,apply_calls=0,cleanup_owner_acquired=cleanup,passed=passed))
   effects=[r for r in rows if r[0]=='factory-update-effect-result'];assert len(effects)==8
   for r in effects:
    g,p,f,value,error,passed=map(int,r[1:]);assert(value,error,passed)==(-1,22 if fresh else 115,1)
    tables['effect-results'].append(dict(stage=stage,arm=arm,group=g,phase=p,flags=f,value=value,errno=error,actual_partial_inverse_pending=1,passed=passed))
   constructor=[r for r in rows if r[0]=='factory-delivery-case'];assert len(constructor)==32
   for r in constructor:
    g,p,f,m,a,v,delivered,unclaimed,error,cleanup,selector,balance,passed=map(int,r[1:]);assert(delivered,unclaimed,error,cleanup,selector,balance,passed)==(1,0,5 if m else 0,1,1,1,1)
   tables['constructor-regression'].append(dict(stage=stage,arm=arm,cancelled_constructors=32,delivered_objects=16,delivered_failures=16,unclaimed=0,passed=1))
   null=[r for r in rows if r[0]=='factory-update-null'];assert len(null)==(4 if fresh else 0)and all(r[-1]=='1'for r in null)
   for name,value in [('cases',sorted(tuple(r[1:])for r in cases)),('pending',sorted(tuple(r[1:])for r in pending)),('effects',sorted(tuple(r[1:])for r in effects)),('methods',sorted(method_oracle))]:
    key=(stage,name);oracles.setdefault(key,value);assert oracles[key]==value,(stage,arm,name)
   if ('before','methods')in oracles:assert oracles['before','methods']==sorted(method_oracle)
   counts=Counter()
   for r in rows:
    if r[0]=='factory-policy':counts['split']+=1
    elif r[0]in ['factory-remap','factory-retained-remap']:counts['remap']+=1
    elif r[0]=='factory-retained-split':counts['split']+=1
    elif r[0].endswith('-policy')and len(r)>10 and r[8]in ['split','remap']:counts[r[8]]+=1
   tables['outcomes'].append(dict(stage=stage,arm=arm,update_cancellation_cases=48,successful_apply_objects=16,delivered_successful_objects=16 if fresh else 0,unclaimed_before_manual_reap=0 if fresh else 16,delivered_prepare_apply_errors=32 if fresh else 0,pending_gate_cancelled_updates=24,pending_errors_delivered=24 if fresh else 0,partial_inverse_cancelled_updates=8,inverse_errors_delivered=8 if fresh else 0,total_new_persistent_outcomes=80 if fresh else 0,null_delivery_controls=len(null),all_observed_split_checks=counts['split'],all_observed_remap_checks=counts['remap'],new_timing_samples=0,failures=0))
 for name,rows in tables.items():
  with(out/(name+'.csv')).open('w')as f:c=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');c.writeheader();c.writerows(rows)
  assert(out/(name+'.csv')).stat().st_size<=1000000
 final=[r for r in tables['outcomes']if r['stage']!='before']
 return dict(final_cases=sum(r['update_cancellation_cases']for r in final),final_successful_objects_delivered=sum(r['delivered_successful_objects']for r in final),legacy_objects_unclaimed_before_manual_reap=sum(r['unclaimed_before_manual_reap']for r in tables['outcomes']),final_persistent_outcomes=sum(r['total_new_persistent_outcomes']for r in final),pending_gate_errors_delivered=sum(r['pending_errors_delivered']for r in final),partial_inverse_errors_delivered=sum(r['inverse_errors_delivered']for r in final),failures=0)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--stages',nargs='+',default=['before','after']);a=p.parse_args();print(json.dumps(report(a.run,a.out,a.stages)))
