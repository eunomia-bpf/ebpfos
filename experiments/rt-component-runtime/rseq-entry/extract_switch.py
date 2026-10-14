#!/usr/bin/env python3
"""Check real-entry switching, result multiplicity, journal rollback and timing scope."""
import argparse,csv,gzip,json,re,statistics
from pathlib import Path

def raw(run,name):return gzip.decompress((run/(name+'.gz')).read_bytes()).decode()
def rows(run,name):return list(csv.DictReader(raw(run,name).splitlines()))
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();checks=[];tables={};timings=[]
 def check(name,ok):assert ok,name;checks.append(dict(check=name,passed=1))
 for mode in ['native','compiled']:
  r=a.run/mode;verdict=rows(r,'verdict.csv')[0]
  check(mode+' exit and verdict',raw(r,'control.rc').strip()=='0' and verdict['failures']=='0')
  check(mode+' explicit cases',verdict['explicit_cases']=='512' and len(rows(r,'cases.csv'))==512)
  check(mode+' held calls',verdict['held_calls']=='8')
  check(mode+' all returned ENOSYS',all(x['result']=='-1' and x['error']=='38' for x in rows(r,'cases.csv')))
  for name in ['cases','counts','operations','ordinary','programs','refusals','switches','verdict']:
   data=rows(r,name+'.csv')
   tables.setdefault(name,[]).extend(dict(x,implementation=mode) for x in data)
  ordinary=[int(x['call_ns']) for x in rows(r,'ordinary.csv')]
  timings.append(dict(implementation=mode,metric='instrumented syscall round trip',samples=len(ordinary),minimum_ns=min(ordinary),median_ns=statistics.median(ordinary),maximum_ns=max(ordinary)))
  final=[x for x in rows(r,'counts.csv') if x['phase']=='trial-7'];check(mode+' stable exit observer',len(final)==2 and all(x['bad_returns']=='0' for x in final))
  if mode=='compiled':
   check('eight synchronous switches and forty refusals',verdict['switches']=='8' and verdict['refusals']=='40')
   switches=rows(r,'switches.csv');check('all trial records',len(switches)==8)
   for i,x in enumerate(switches):
    check('trial '+str(i)+' held old whole call',x['held_entered']=='1' and x['held_timeout']=='0' and x['held_first']==x['held_last']==x['old_version'] and x['held_result']=='-1' and x['held_errno']=='38')
    check('trial '+str(i)+' publication precedes drain',int(x['new_calls_while_held'])>0 and x['update_returned_while_held']=='0' and x['update_result']=='0' and int(x['publication_observed_ns'])<int(x['update_return_ns']))
    check('trial '+str(i)+' compiled journal commits after drain',x['waiting_state']=='2' and int(x['waiting_epoch'])==i+1 and x['final_state']=='1' and int(x['final_epoch'])==i+2)
   refusal=rows(r,'refusals.csv');check('failure leaves complete journal unchanged',len(refusal)==8 and all(x['unchanged']=='1' and x['epoch_before']==x['epoch_after'] and x['state_before']==x['state_after']=='1' for x in refusal))
   expected={'stale-epoch-refusal':-116,'stale-old-refusal':-1,'wrong-context-refusal':-22,'wrong-target-refusal':-22,'sleepable-refusal':-22}
   for name,value in expected.items():
    hits=[x for x in rows(r,'operations.csv') if x['name']==name];check(name,len(hits)==8 and all(int(x['result'])==value for x in hits))
   calls=sum(int(x['calls']) for x in final);check('one original per actual syscall exit',calls==int(final[0]['syscall_exits']) and all(x['entered']==x['calls']==x['completed'] and x['bad']=='0' for x in rows(r,'counts.csv')))
   for i in range(8):
    pair=[x for x in rows(r,'counts.csv') if x['phase']=='trial-'+str(i)];prior=0 if i==0 else int(next(x['syscall_exits'] for x in rows(r,'counts.csv') if x['phase']=='trial-'+str(i-1)))
    n=int(pair[0]['syscall_exits'])-prior;check('trial '+str(i)+' conserved explicit/probe/workload calls',n==162+int(switches[i]['probes']) and sum(int(x['calls']) for x in pair)==int(pair[0]['syscall_exits']))
   for col in ['publication_observed_ns','update_return_ns','release_to_return_ns']:
    ns=[int(x[col]) for x in switches];timings.append(dict(implementation=mode,metric=col,samples=len(ns),minimum_ns=min(ns),median_ns=statistics.median(ns),maximum_ns=max(ns)))
   for v,name in [(1,'__x64_sys_rseq'),(2,'v2___x64_sys_rseq')]:
    log=raw(r,f'component{v}-verifier.log');check('version '+str(v)+' original independently checked','Validating '+name+'()' in log and 'limit 1000000' in log)
    check('version '+str(v)+' unchanged whole return domain',rows(a.run,f'v{v}-returns.csv')==[dict(kind='return',value='-38')])
  else:check('native retains original implementation',all(x['calls']=='0' and x['bad']=='0' for x in rows(r,'counts.csv')))
 check('explicit differential',raw(a.run/'native','cases.csv')==raw(a.run/'compiled','cases.csv'))
 for i in range(8):check('BusyBox output '+str(i),raw(a.run/'native',f'busybox-{i}.stdout')==raw(a.run/'compiled',f'busybox-{i}.stdout'))
 tables['timings']=timings;tables['checks']=checks
 for name,data in tables.items():
  assert data,name;target=a.out/('switch-'+name+'.csv')
  with target.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert target.stat().st_size<=1_000_000,target
 print(json.dumps(dict(checks=len(checks),failures=0,tables=len(tables))))
if __name__=='__main__':main()
