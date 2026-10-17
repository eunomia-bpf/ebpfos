#!/usr/bin/env python3
"""Recover ordered master-chain visits and check both admitted forms."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000
MOUNT=1024;STRIDE=320;FROM=64;FLAGS=264;GROUP=280;MASTER=224

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(name,data):
  with (HERE/name).open('w') as f:
   w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv')
 assert len(native)==1246 and len(cases)==2492
 assert rows('compiled/verdict.csv')==[dict(cases='2492',admitted='2',errors='0')]
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced_result']==n['expected'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3]
  assert identity==int(n['id']) and (result,count)==(int(n['result']),int(n['events']))
  events=[words[i:i+3] for i in range(3,len(words),3)];assert len(events)==count
  cursor=0
  def take(off,flags):
   nonlocal cursor
   e=events[cursor];cursor+=1;assert e[:2]==[off,flags],(identity,cursor,e,off,flags);return e[2]
  fromoff=MOUNT if n['alias']=='1' else FROM
  flags=take(fromoff+FLAGS,8);assert flags==int(n['flags'])
  visited=backedges=0;match_index=-1;reason='not_shared';model=0;cached_group=0
  if flags&1:
   to_root=take(MOUNT+32,528);mp_dentry=take(448+16,528)
   assert to_root==BASE+(512 if n['root_match']=='1' else 576) and mp_dentry==BASE+512
   reason='root_mismatch'
   if to_root==mp_dentry:
    cached_group=take(fromoff+GROUP,8);assert cached_group==int(n['group'])&0xffffffff
    current=BASE+MOUNT;reason='chain_end'
    while True:
     index=(current-BASE-MOUNT)//STRIDE
     assert 0<=index<int(n['length']) and current==BASE+MOUNT+index*STRIDE
     group=take(current-BASE+GROUP,8);visited+=1
     if cached_group and group==cached_group:
      model=1;reason='peer';match_index=index;break
     master=take(current-BASE+MASTER,528)
     assert master==(current+STRIDE if index+1<int(n['length']) else 0)
     if not master:break
     backedges+=1;current=master
  assert cursor==count and model==result
  assert not any(e[1]&256 for e in events)
  edges.append(dict(id=identity,kind=n['kind'],length=n['length'],flags=n['flags'],group=n['group'],match=n['match'],root_match=n['root_match'],duplicate=n['duplicate'],alias=n['alias'],gated_null=n['gated_null'],result=result,reads=count,visited=visited,backedges=backedges,first_match=match_index,reason=reason,raw=str(raw)))
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])]
  assert c['result']==c['oracle']==n['result'] and c['events']==n['events']
  assert int(c['calls'])==int(c['pending'])+3
  assert int(c['pending'])==e['backedges']//int(c['quantum'])==int(c['phase1'])
 measured=[];headers=None
 for r in rows('compiled/admission.csv'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert r['rc']=='0' and "('overmount_step') is safe for any args" in log and "('probe_read') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(r['rc'])<0;rejection=next(l for l in log.splitlines() if 'infinite loop' in l or 'too complex' in l or 'too large' in l)
  text=read(f'shape-{q}.log')
  m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',text);assert m
  cells,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0))
  if q:
   assert (cells,size,spills)==(16,128,10)
   found=dict((int(n),h) for n,h in re.findall(r'^phase,(\d+),(.+)$',text,re.M))
   assert found=={1:'propagation_would_overmount.bb.3'}
   if headers:assert headers==found
   headers=found
  selected=[c for c in cases if int(c['quantum'])==q]
  measured.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],map_bytes=r['map_bytes'],record_bytes=size,spills=spills,source_loops=loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q>0),independent_group=int(q==16),cases=len(selected),reads=sum(int(c['events']) for c in selected),writes=0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 count=sum(e['backedges'] for e in edges)
 assert count==sum(int(c['phase1']) for c in cases if c['quantum']=='1')
 boundaries=[dict(phase=1,source_edge='propagation_would_overmount.bb.4 -> propagation_would_overmount.bb.3',header=headers[1],executed_backedges=count,cases=sum(e['backedges']>0 for e in edges),saved_state='already-read non-NULL master pointer; cached from group and nonzero comparison; other cross-block values',resume='make saved master current and read its group; do not repeat sharing/root gates or cached from group read',source_writes=0,raw=str(raw))]
 coverage=[]
 for category,predicate in [('not_shared',lambda e:e['reason']=='not_shared'),('root_mismatch',lambda e:e['reason']=='root_mismatch'),('peer',lambda e:e['reason']=='peer'),('chain_end',lambda e:e['reason']=='chain_end'),('zero_group_walk',lambda e:e['group']=='0' and e['visited']>0),('negative_group',lambda e:int(e['group'])<0),('first_peer_shortcut',lambda e:e['first_match']==0),('duplicate_peer',lambda e:e['duplicate']=='1'),('same_from_and_to',lambda e:e['alias']=='1'),('gated_null',lambda e:e['gated_null']=='1'),('257_mounts',lambda e:e['length']=='257')]:
  subset=[e for e in edges if predicate(e)];assert subset
  coverage.append(dict(category=category,cases=len(subset),reads=sum(e['reads'] for e in subset),backedges=sum(e['backedges'] for e in subset),positive=sum(e['result'] for e in subset),raw=str(raw)))
 layout=read('source-layout-reduction.log')
 assert all(f'layout,{name},{size}' in layout for name,size in [('mount',312),('vfsmount',32),('mountpoint',32)])
 sel=json.loads(read('selection.json'))
 priority=[dict(function='propagation_would_overmount',wk_run=sel['wk_run'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],original_admitted=int(sel['per_function']['admitted']),original_admission_gain=0,new_operations=0)]
 for name,data in [('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('priority.csv',priority),('native.csv',native),('cases.csv',cases)]:write(name,data)
 print(json.dumps(dict(original_native_calls=len(native),compiled_comparisons=len(cases),reads=sum(m['reads'] for m in measured),backedges=count,pending=sum(m['pending'] for m in measured),errors=0,measured=measured)))
if __name__=='__main__':main()
