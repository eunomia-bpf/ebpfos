#!/usr/bin/env python3
"""Check retained effect recovery against separate real native/compiled guests."""
import argparse,csv,gzip,hashlib,io,json,subprocess,sys
from collections import Counter
from pathlib import Path

def report(run,out):
 run=Path(run);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 def records(p):return list(csv.reader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
 tables={n:[]for n in ['cases','methods','objects','regressions','outcomes','images']};oracles={};baseline=None
 for stage in ['before','after']:
  subprocess.run([sys.executable,str(Path(__file__).with_name('waiter_report.py')),'--run',str(run/stage),'--out',str(out/(stage+'-regression'))],check=True,capture_output=True)
  for arm in ['native','compiled']:
   root=run/stage/arm;rows=records(root/'aligned.csv.gz');programs={int(r[1]):int(r[2])for r in rows if r[0]=='factory-loaded'}
   cases=[r for r in rows if r[0]=='factory-effect-case'];assert len(cases)==48
   assert {tuple(map(int,r[1:5]))for r in cases}=={(g,p,f,m)for g in range(2)for p in range(2)for f in range(2)for m in range(6)}
   buffered={0:[],1:[]};methods=[];ordinary=[];case_rows=[]
   for r in rows:
    if r[0]in ['factory-effect-restored-object','factory-effect-pending-object','factory-effect-restored-policy','factory-effect-pending-policy']:
     buffered[int(r[1])].append(r);continue
    if r[0]=='factory-effect-case':
     g,p,f,m,v,result,error,layout,cursor,initial,pending,blocked,total,accepted,delivered,size=map(int,r[1:17]);history,passed=r[17:]
     assert v==(g+1 if p==0 else 2-g)and result==-1 and(accepted,delivered,size,history,passed)==(3,3,5,'AuvBC','1')
     want_error=11 if m==0 else (22 if m==3 else 9 if m==4 else 34 if m==5 else 125)if stage=='after'else(9 if m==4 else 125)
     assert error==want_error,(stage,arm,r)
     if stage=='after':
      assert(initial,layout,cursor,pending,blocked,total)==(int(m>0),2 if m in [3,5]else 1,0 if m==0 else 1 if m==3 else 2,int(m>=3),2 if m>=3 else 0,3 if m in [3,5]else int(m>0)),r
     else:assert(initial,layout,cursor,pending,blocked,total)==(0,2 if m>=2 else 1,0,0,0,int(m>0)),r
     events=buffered[g];buffered[g]=[]
     assert Counter(x[0]for x in events)==Counter({'factory-effect-restored-object':2,'factory-effect-restored-policy':8,**({'factory-effect-pending-object':1,'factory-effect-pending-policy':4}if pending else{})}),(stage,arm,r,Counter(x[0]for x in events))
     for x in events:
      assert list(map(int,x[1:4]))==[g,p,f]
      role,version,program=map(int,x[4:7]);assert version==v and program==(programs[v]if arm=='compiled'else 0)
      common=dict(stage=stage,arm=arm,group=g,phase=p,flags=f,mode=m,role=role,version=version,program=program,origin=x[0])
      if x[0].endswith('-object'):
       assert int(x[7])==program;tables['objects'].append(dict(**common,split_program=program,remap_program=program))
      else:
       shared=int(x[7]);method=x[8];actual=int(x[9]);assert method in ['split','remap']and actual==(-22 if v==2 and(method=='split'or not shared)else 0)and x[10]=='1'
       tables['methods'].append(dict(**common,shared=shared,method=method,result=actual,passed=1));methods.append((g,p,f,m,role,v,x[0],shared,method,actual))
     row=dict(stage=stage,arm=arm,group=g,phase=p,flags=f,mode=m,version=v,update_result=result,update_errno=error,layout_on_return=layout,inverse_cursor_on_return=cursor,api_inverse_calls_on_return=initial,recovery_pending=pending,blocked_constructor_and_prepare=blocked,inverse_calls_including_manual_control_repair=total,accepted_final=accepted,delivered_final=delivered,consumer_bytes=size,consumer_history=history,passed=1)
     tables['cases'].append(row);case_rows.append(tuple(value for key,value in row.items()if key not in ['stage','arm']))
   assert not any(buffered.values())
   key=(stage,'cases');normal=sorted(case_rows)
   if key not in oracles:oracles[key]=normal
   assert oracles[key]==normal
   key=(stage,'methods');normal=sorted(methods)
   if key not in oracles:oracles[key]=normal
   assert oracles[key]==normal
   null=[r for r in rows if r[0]=='factory-effect-null-inverse'];assert len(null)==(4 if stage=='after'else 0)
   assert all(r[-1]=='1'for r in null)
   faults=[r for r in rows if r[0]=='factory-restore-fault'];success=[r for r in rows if r[0]=='factory-success-flags'];assert len(faults)==len(success)==8
   for r in faults:assert list(map(int,r[4:]))==[-1,9,125,1,1,1,1,1]
   for r in success:
    g,p,f,old,installed,callback,selected,inherited,descriptors,restored=map(int,r[1:]);assert old==(g+1 if p==0 else 2-g)and installed==3-old and callback==selected==f and inherited==1-f and descriptors==restored==1
   # Retained source-method regressions exclude the new effect cases. Native
   # addresses and program IDs are dynamic; source arguments/results remain.
   for r in rows:
    tag=r[0]
    if tag=='factory-policy':
     g,p,obj,v,program,shared,kind=map(int,r[1:8]);method='split';actual=int(r[9]);want=-22 if v==2 and(not shared or kind==0)else 0;signature=(tag,g,p,obj,v,shared,kind,method,actual)
    elif tag in ['factory-remap','factory-retained-remap']:
     g,p,obj,v,program,shared,kind=map(int,r[1:8]);method='remap';actual=int(r[8]);want=-22 if v==2 and not shared else 0;signature=(tag,g,p,obj,v,shared,kind,method,actual)
    elif tag in ['factory-rollback-policy','factory-pending-policy','factory-recovery-policy','factory-success-policy']:
     g,p,f,role,v,program,shared=map(int,r[1:8]);method=r[8];actual=int(r[9]);want=-22 if v==2 and(method=='split'or not shared)else 0;signature=(tag,g,p,f,role,v,shared,method,actual)
    else:continue
    assert actual==want and r[-1]=='1'and program==(programs[v]if arm=='compiled'else 0);ordinary.append(signature)
   assert Counter(r[-2]for r in ordinary)==Counter(split=208,remap=176)
   if baseline is None:baseline=sorted(ordinary)
   assert baseline==sorted(ordinary)
   tables['regressions'].append(dict(stage=stage,arm=arm,existing_split_checks=208,existing_remap_checks=176,selector_restore_faults=8,successful_update_exec_probes=8,null_inverse_refusals=len(null),passed=1))
   counts=Counter(r[-2]for r in methods);expected=Counter(split=240,remap=240)if stage=='after'else Counter(split=192,remap=192);assert counts==expected
   tables['outcomes'].append(dict(stage=stage,arm=arm,cases=48,pending_effect_inverses=sum(int(r[4])in [3,5]for r in cases)if stage=='after'else 0,pending_selector_restores=8 if stage=='after'else 0,blocked_acquisitions=48 if stage=='after'else 0,new_split_checks=counts['split'],new_remap_checks=counts['remap'],total_split_checks=208+counts['split'],total_remap_checks=176+counts['remap'],consumer_bytes=240,failed=0,source_policy_changed=0,new_call_timing_samples=0))
   command=json.loads(gzip.decompress((run/stage/(arm+'-command.json.gz')).read_bytes()));tables['images'].append(dict(stage=stage,arm=arm,image_sha256=command.get('image_sha256',''),version=gzip.decompress((root/'version.gz').read_bytes()).decode().strip()))
 for name,rs in tables.items():
  with(out/(name+'.csv')).open('w')as f:
   writer=csv.DictWriter(f,fieldnames=list(rs[0]),lineterminator='\n');writer.writeheader();writer.writerows(rs)
  assert(out/(name+'.csv')).stat().st_size<=1000000
 return dict(cases=192,final_cases=96,failed=0,final_consumer_bytes=480,final_pending_inverses=32,final_pending_selector=16,final_blocked_acquisitions=96)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(report(a.run,a.out)))
