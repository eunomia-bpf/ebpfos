#!/usr/bin/env python3
"""Recover the process-group edge and short circuits from native access order."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000;GROUP=64;OTHER_GROUP=256;SESSION=448;OTHER_SESSION=640
TASK=4096;PARENT=TASK+257*2368;SIGNAL=PARENT+257*2368;PARENT_SIGNAL=SIGNAL+257*720

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(name,data):
  with (HERE/name).open('w') as f:
   w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==2307 and len(cases)==4614
 assert rows('compiled/verdict.csv')==[dict(cases='4614',admitted='2',errors='0')]
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced_result']==n['expected'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3]
  assert identity==int(n['id']) and (result,count)==(int(n['result']),int(n['events']))
  events=[words[i:i+3] for i in range(3,len(words),3)];assert len(events)==count
  cursor=visited=backedges=ignored=exited=init=same_group=other_session=nonleader=leader_nonempty=0;witness=-1
  def take(off,flags):
   nonlocal cursor
   e=events[cursor];cursor+=1;assert e[:2]==[off,flags],(identity,cursor,e,off,flags);return e[2]
  if n['null_group']=='1':assert result==1 and count==0
  else:
   link=take(GROUP+64,528)
   for i in range(int(n['tasks'])):
    physical=(i*37)%257;at=TASK+2368*physical;parent=PARENT+2368*physical;signal=SIGNAL+720*physical;ps=PARENT_SIGNAL+720*physical
    assert link==BASE+at+1240
    visited+=1;skip=False
    if i==int(n['ignored']):ignored+=1;skip=True
    else:
     state=take(at+1000,8)
     if state:
      exit_signal=take(at+1008,8)
      if exit_signal<(1<<31):
       sp=take(at+1488,528);assert sp==BASE+signal
       nxt=take(at+1272,528);assert nxt in (BASE+signal+16,BASE+at+1272)
       if nxt==BASE+signal+16:exited+=1;skip=True
       else:leader_nonempty+=1
      else:nonleader+=1
     if not skip:
      rp=take(at+1112,528);assert rp==BASE+parent
      tgid=take(parent+1108,8)
      if tgid==1:init+=1;skip=True
      else:
       sp=take(parent+1488,528);assert sp==BASE+ps
       pgrp=take(ps+152,528);assert pgrp in (BASE+GROUP,BASE+OTHER_GROUP)
       if pgrp==BASE+GROUP:same_group+=1;skip=True
       else:
        parent_session=take(ps+160,528);assert parent_session in (BASE+SESSION,BASE+OTHER_SESSION)
        child_signal=take(at+1488,528);assert child_signal==BASE+signal
        child_session=take(signal+160,528);assert child_session==BASE+SESSION
        if parent_session==child_session:assert result==0;witness=i;break
        other_session+=1;skip=True
    assert skip
    link=take(at+1240,528)
    if link:backedges+=1
   else:assert result==1 and link==0
  assert cursor==count and not any(e[1]&256 for e in events)
  edges.append(dict(id=identity,kind=n['kind'],tasks=n['tasks'],ignored_task=n['ignored'],null_group=n['null_group'],result=result,reads=count,visited=visited,backedges=backedges,ignored=ignored,exited_empty=exited,parent_init=init,parent_same_group=same_group,parent_other_session=other_session,nonleader=nonleader,leader_nonempty=leader_nonempty,witness=witness,raw=str(raw)))
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];q=int(c['quantum'])
  assert c['result']==c['oracle']==n['result'] and c['events']==n['events']
  assert int(c['pending'])==e['backedges']//q and int(c['calls'])==int(c['pending'])+3 and c['phase1']==c['pending']
 measured=[]
 for r in rows('compiled/admission.csv'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert r['rc']=='0' and "('reference_step') is safe for any args" in log and "('probe_read') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(r['rc'])<0;rejection=next(l for l in log.splitlines() if 'infinite loop' in l or 'too complex' in l or 'too large' in l)
  text=read(f'shape-{q}.log')
  m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',text);assert m
  cells,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0))
  if q:assert (cells,size,spills)==(15,120,9) and 'phase,1,will_become_orphaned_pgrp.bb.2' in text
  selected=[c for c in cases if int(c['quantum'])==q]
  measured.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],map_bytes=r['map_bytes'],record_bytes=size,spills=spills,source_loops=loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q>0),independent_group=int(q==16),cases=len(selected),reads=sum(int(c['events']) for c in selected),writes=0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 total=sum(e['backedges'] for e in edges)
 assert total==sum(int(c['phase1']) for c in cases if c['quantum']=='1')
 boundaries=[dict(phase=1,source_edge='will_become_orphaned_pgrp.bb.9 -> will_become_orphaned_pgrp.bb.2',header='will_become_orphaned_pgrp.bb.2',executed_backedges=total,cases=sum(e['backedges']>0 for e in edges),saved_state='already loaded next link %72 and containing task %74 assigned to PHI %16; original group %3 and ignored task %6',resume='compare saved next task with ignored task then follow original exit/parent/group/session gates; never reread prior link',source_writes=0,raw=str(raw))]
 coverage=[]
 for category,predicate in [('null_group',lambda e:e['null_group']=='1'),('empty_group',lambda e:e['tasks']=='0'),('ignored',lambda e:e['ignored']>0),('exited_empty',lambda e:e['exited_empty']>0),('parent_init',lambda e:e['parent_init']>0),('same_group',lambda e:e['parent_same_group']>0),('other_session',lambda e:e['parent_other_session']>0),('negative_exit_signal',lambda e:e['nonleader']>0),('leader_nonempty',lambda e:e['leader_nonempty']>0),('witness_first',lambda e:e['witness']==0),('witness_middle',lambda e:0<e['witness']<int(e['tasks'])-1),('witness_last',lambda e:e['witness']>0 and e['witness']==int(e['tasks'])-1),('ignored_witness',lambda e:e['kind']=='4'),('257_tasks',lambda e:e['tasks']=='257'),('gated_null_fields',lambda e:e['kind']=='6')]:
  subset=[e for e in edges if predicate(e)];assert subset,category
  coverage.append(dict(category=category,cases=len(subset),reads=sum(e['reads'] for e in subset),backedges=sum(e['backedges'] for e in subset),orphaned=sum(e['result'] for e in subset),raw=str(raw)))
 layout=read('source-layout-reduction.log');assert all(f'layout,{name},{size}' in layout for name,size in [('pid',128),('task_struct',2368),('signal_struct',720),('hlist_node',16)])
 sel=json.loads(read('selection.json'));assert not sel['previous_measured_readmes']
 priority=[dict(function='will_become_orphaned_pgrp',wk_run=sel['wk_run'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],original_admitted=int(sel['per_function']['admitted']),original_admission_gain=0,new_operations=0)]
 for name,data in [('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('priority.csv',priority),('native.csv',native),('cases.csv',cases)]:write(name,data)
 print(json.dumps(dict(original_native_calls=len(native),compiled_comparisons=len(cases),reads=sum(m['reads'] for m in measured),backedges=total,errors=0,measured=measured)))
if __name__=='__main__':main()
