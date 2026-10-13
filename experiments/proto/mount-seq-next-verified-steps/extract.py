#!/usr/bin/env python3
"""Check successor histories, source position writes and both returning edges."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000
MOUNT=1024;STRIDE=320;RB=64;IDENTITY=272;POS=16

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(name,data):
  with (HERE/name).open('w') as f:w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==3672 and len(cases)==7344
 assert rows('compiled/verdict.csv')==[dict(cases='7344',admitted='2',errors='0')]
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced_result']==n['model'] and n['position']==n['expected_position'] and n['errors']==n['input_errors']=='0'
  w=list(map(int,line.split()));identity,result,position,count=w[:4];assert identity==int(n['id']) and (result,position,count)==(int(n['result']),int(n['position']),int(n['events']))
  events=[w[i:i+3] for i in range(4,len(w),3)];assert len(events)==count
  cursor=0
  def take(off,flags):
   nonlocal cursor
   e=events[cursor];cursor+=1;assert e[:2]==[off,flags],(identity,cursor,e,off,flags);return e[2]
  original=BASE+MOUNT+STRIDE*int(n['query']);node=original+RB;packed=take(node-BASE,1040);descend=ascend=0;successor=0
  if packed!=node:
   right=take(node-BASE+8,528)
   if right:
    current=right
    while True:
     left=take(current-BASE+16,528)
     if not left:successor=current;break
     descend+=1;current=left
   else:
    current=node
    while True:
     parent=take(current-BASE,1040)&~3
     if not parent:break
     right=take(parent-BASE+8,528)
     if current!=right:successor=parent;break
     ascend+=1;current=parent
  model=successor-RB if successor else 0
  value=take((successor-RB if successor else original)-BASE+IDENTITY,16)
  if not successor:value=(value+1)&((1<<64)-1)
  assert model==result and value==position
  assert take(POS,272)==position and cursor==count
  assert sum(e[1]&256!=0 for e in events)==1 and events[-1][:2]==[POS,272]
  edges.append(dict(id=identity,kind=n['kind'],variant=n['variant'],tag=n['tag'],nodes=n['nodes'],query=n['query'],rank=n['rank'],next=n['next'],detached=n['detached'],result=result,position=position,reads=count-1,writes=1,left_backedges=descend,parent_backedges=ascend,wrapped_position=int(not successor and position==0),raw=str(raw)))
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])]
  assert c['result']==c['oracle']==n['result'] and c['position']==c['expected_position']==n['position'] and c['events']==n['events']
  assert int(c['calls'])==int(c['pending'])+3 and int(c['pending'])==(e['left_backedges']+e['parent_backedges'])//int(c['quantum'])
  assert int(c['phase1'])+int(c['phase2'])==int(c['pending'])
  if c['quantum']=='1':assert (int(c['phase1']),int(c['phase2']))==(e['left_backedges'],e['parent_backedges'])
 measured=[];headers=None
 for r in rows('compiled/admission.csv'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert r['rc']=='0' and "('mount_next_step') is safe for any args" in log and "('probe_read') is safe for any args" in log and "('probe_write') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(r['rc'])<0;rejection=next(l for l in log.splitlines() if 'infinite loop' in l or 'too complex' in l or 'too large' in l)
  text=read(f'shape-{q}.log');m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',text);assert m
  cells,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==2 and (remaining,cuts)==((0,2) if q else (2,0))
  if q:
   assert (cells,size,spills)==(21,168,15);found=dict((int(n),h) for n,h in re.findall(r'^phase,(\d+),(.+)$',text,re.M))
   if headers:assert headers==found
   headers=found
  selected=[c for c in cases if int(c['quantum'])==q]
  measured.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],map_bytes=r['map_bytes'],record_bytes=size,spills=spills,source_loops=loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q>0),independent_group=int(q==16),cases=len(selected),reads=sum(int(c['events'])-1 for c in selected),writes=len(selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 boundaries=[]
 for phase,origin,key,saved,resume in [
  (1,'m_next.bb.2 -> m_next.bb.2','left_backedges','already-read non-NULL left child; original mount and output-position pointer; other cross-block values','read saved child left link; continue successor descent'),
  (2,'m_next.bb.4 -> m_next.bb.3','parent_backedges','masked parent after right-child comparison; original mount and output-position pointer; other cross-block values','make saved parent current; read its packed parent field')]:
  count=sum(e[key] for e in edges);assert count==sum(int(c[f'phase{phase}']) for c in cases if c['quantum']=='1')
  boundaries.append(dict(phase=phase,source_edge=origin,header=headers[phase],executed_backedges=count,cases=sum(e[key]>0 for e in edges),saved_state=saved,resume=resume,position_writes_before_pending=0,raw=str(raw)))
 coverage=[]
 for category,predicate in [('successor',lambda e:e['result']!=0),('end',lambda e:e['result']==0),('complete_balanced',lambda e:e['kind']=='0'),('left_chain',lambda e:e['kind']=='1'),('right_chain',lambda e:e['kind']=='2'),('alternating_chain',lambda e:e['kind']=='3'),('detached',lambda e:e['detached']=='1'),('high_bit_ids',lambda e:e['variant']=='1'),('near_maximum_ids',lambda e:e['variant']=='2'),('wrapped_end_position',lambda e:e['wrapped_position']==1),('63_mounts',lambda e:e['nodes']=='63')]:
  subset=[e for e in edges if predicate(e)];assert subset
  coverage.append(dict(category=category,cases=len(subset),reads=sum(e['reads'] for e in subset),writes=sum(e['writes'] for e in subset),left_backedges=sum(e['left_backedges'] for e in subset),parent_backedges=sum(e['parent_backedges'] for e in subset),raw=str(raw)))
 layout=read('source-layout-reduction.log');assert 'layout,mount,312' in layout and 'field,mnt_node,64' in layout and 'field,mnt_id_unique,272' in layout
 sel=json.loads(read('selection.json'));priority=[dict(function='m_next',wk_run=sel['wk_run'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],original_admitted=int(sel['per_function']['admitted']),original_admission_gain=0,new_operations=0)]
 for name,data in [('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('priority.csv',priority),('native.csv',native),('cases.csv',cases)]:write(name,data)
 print(json.dumps(dict(original_native_calls=len(native),compiled_comparisons=len(cases),reads=sum(m['reads'] for m in measured),writes=sum(m['writes'] for m in measured),pending=sum(m['pending'] for m in measured),errors=0,measured=measured)))
if __name__=='__main__':main()
