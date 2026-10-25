#!/usr/bin/env python3
"""Check the shared runtime's file-trial outputs; no guest execution here."""
import argparse,csv,gzip,io,json,math,statistics,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from runtime.link.pipeline import check_plan
from runtime.measure.measurement import table
def rows(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--runs',nargs='+',default=['observed-history','cost-history']);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 processes=[];jobs=[];windows=[];rollbacks=[];distributions=[];admissions=[];commands=[];differentials=[];recoveries=[]
 phases=['00-before','01-trial','02-after','03-native']
 for run in a.runs:
  root=a.raw/run;plan=json.loads(gzip.decompress((root/'plan.json.gz').read_bytes()));check_plan(plan,root)
  for session in range(2):
   requests=[json.loads(x)for x in gzip.decompress((root/f'session-{session}-requests.jsonl.gz').read_bytes()).splitlines()]
   replies=[json.loads(x)for x in gzip.decompress((root/'compiled'/f'session-{session}/commands.jsonl.gz').read_bytes()).splitlines()]
   assert replies[-1]['active']==[]and replies[-1]['history_depth']==0
   for i,r in enumerate(replies):
    commands.append(dict(run=run,session=session,command=i,request=json.dumps(requests[i]),reply=json.dumps(r)))
    if r['op']=='link':
     admissions.extend(dict(run=run,session=session,command=i,**f)for f in r['functions'])
    if 'differential'in r:
     d=r['differential'];assert d['checked']is True and r['children_drained']is True
     assert d['equal']==(r['errno']==0);assert r['workload_errno']==0 and r['wait_status']==0
     differentials.append(dict(run=run,session=session,command=i,pid=r['pid'],**d))
    if r.get('recovered_pending')is True:
     assert r['errno']==0 and r['history_depth']==2 and {b['version']for b in r['bindings']}=={2}
     recoveries.append(dict(run=run,session=session,command=i,history_depth=r['history_depth'],versions=json.dumps(r['bindings'])))
    if 'failure_rollback'in r:
     undo=r['failure_rollback'];assert session==0 and r['errno']in [-10,-74] and r['children_drained']is True
     assert r['wait_status']==(7*256 if r['errno']==-10 else 0)
     expected=requests[i].get('expect_failure_rollback_errno',0)
     assert undo['errno']==expected and len(undo['bindings'])==3
     if expected:
      assert expected==-1 and requests[i]['expect_recovery_pending']is True and undo['recovery_pending']is True and undo['selection_known']is False
      assert undo['history_depth']==2 and {b['version']for b in undo['bindings']}=={2}
     else:assert undo['history_depth']==1 and {b['version']for b in undo['bindings']}=={1}
     rollbacks.append(dict(run=run,session=session,pid=r['pid'],workload_errno=r['errno'],wait_status=r['wait_status'],children_drained=r['children_drained'],rollback_errno=undo['errno'],history_depth=undo['history_depth'],versions=json.dumps(undo['bindings'])))
  for arm in ['native','compiled']:
   identities=set();switches=[]
   for stage,phase in enumerate(phases):
    spans=[];order=[]
    for group in range(2):
     d=root/arm;process=rows(d/f'file-{group}-{phase}-process.csv.gz')[0];local=rows(d/f'file-{group}-{phase}-jobs.csv.gz');n=int(process['jobs'])
     assert process['errors']=='0'and int(process['pid'])==int(process['pgrp'])>0
     assert int(process['sequence'])==2*(stage+1)*n and int(process['own_count'])==(stage+1)*n
     identities.add((process['device'],process['inode']));assert int(process['inode'])>0
     assert len(local)==n and [int(x['job'])for x in local]==list(range(n))
     assert all(x['errors']=='0'and int(x['elapsed_ns'])>0 for x in local)
     assert sum(int(x['checks'])for x in local)+4==int(process['checks'])
     sequences=[int(x['sequence'])for x in local];assert sequences==sorted(sequences)
     order.extend((int(x['sequence']),group)for x in local)
     begin,end=int(process['begin_ns']),int(process['end_ns']);assert end>begin;spans.append((begin,end))
     processes.append(dict(run=run,arm=arm,phase=phase,**process));jobs.extend(dict(run=run,arm=arm,phase=phase,group=group,**x)for x in local)
     times=sorted(int(x['elapsed_ns'])for x in local)
     distributions.append(dict(run=run,arm=arm,phase=phase,group=group,requests=n,median_ns=statistics.median(times),p95_ns=times[math.ceil(.95*n)-1],p99_ns=times[math.ceil(.99*n)-1],max_ns=max(times),scope='whole file transaction including user lock wait and checks; not binding or single-call cost'))
    order.sort();assert [x[0]for x in order]==list(range(2*stage*n+1,2*(stage+1)*n+1))
    changes=sum(x[1]!=y[1]for x,y in zip(order,order[1:]));switches.append(changes)
    windows.append(dict(run=run,arm=arm,phase=phase,transactions=2*n,owner_switches=changes,overlap_ns=min(x[1]for x in spans)-max(x[0]for x in spans),makespan_ns=max(x[1]for x in spans)-min(x[0]for x in spans),sequence=2*(stage+1)*n))
   assert len(identities)==1 and max(switches)>1
 summary=dict(eligible_boots=2*len(a.runs),transactions=len(jobs),checks=sum(int(x['checks'])for x in processes),stdout_comparisons=8*len(a.runs),automatic_rollback_attempts=len(rollbacks),automatic_rollbacks=sum(r['rollback_errno']==0 for r in rollbacks),pending_recoveries=len(recoveries),in_guest_comparisons=len(differentials),in_guest_matches=sum(d['equal']for d in differentials),in_guest_mismatches=sum(not d['equal']for d in differentials),roots=3,new_linked_names=0,scope='same-source wrappers with checked native state-changing helpers; code rollback preserves committed file effects')
 for name,data in [('processes',processes),('jobs',jobs),('windows',windows),('rollbacks',rollbacks),*([('recoveries',recoveries)]if recoveries else[]),('distributions',distributions),('admissions',admissions),('commands',commands),*([('differentials',differentials)]if differentials else[]),('summary',[dict(metric=k,value=v)for k,v in summary.items()])]:table(a.out,name,data)
 print(json.dumps(summary))
if __name__=='__main__':main()
