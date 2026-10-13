#!/usr/bin/env python3
"""Check ordered native reads, all three backedges and compiled prefixes."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==403 and len(cases)==806
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced_result']==n['expected'] and n['errors']==n['input_errors']=='0'
  w=list(map(int,line.split()));identity,result,count=w[:3];assert identity==int(n['id']) and result==int(n['result'])
  events=[w[i:i+3] for i in range(3,len(w),3)];assert len(events)==count==int(n['reads'])
  outer=left=right=visits=lookups=0;loop_prefix=0
  # The optimized source reads the left exponent once before its outer loop.
  indices=[i for i,e in enumerate(events) if e[:2]==[8*8,0]]
  if indices:
   cursor=indices[0];loop_prefix=cursor
   def take(off,kind):
    nonlocal cursor
    e=events[cursor];cursor+=1;assert e[:2]==[off,kind],(identity,cursor,e,off,kind);return e[2]
   bits=take(8*8,0);assert bits==int(n['left_bits']) and bits<=8
   buckets=take(9*8,1)-BASE
   bheader=(8 if n['alias']=='1' else 14)*8;done=False;answer=1
   for i in range(1<<bits):
    node=take(buckets+i*8,1)
    if node:
     bbits=take(bheader,0);bbuckets=take(bheader+8,1)-BASE
     assert bbits==int(n['right_bits']) and bbits<=8
     while node:
      visits+=1;ip=take(node-BASE+16,0)
      key=((ip*7046029254386353131)&((1<<64)-1))>>(64-bbits) if bbits else 0
      address=bbuckets+key*8
      while True:
       candidate=take(address,1)
       if not candidate:answer=0;done=True;break
       lookups+=1;value=take(candidate-BASE+16,0)
       if value==ip:break
       right+=1;address=candidate-BASE
      if done:break
      node=take(node-BASE,1)
      if node:left+=1
    if done:break
    if i+1<(1<<bits):outer+=1
   assert answer==result and cursor==count,(identity,cursor,count,result,answer)
  edges.append(dict(id=identity,kind=n['kind'],left_bits=n['left_bits'],right_bits=n['right_bits'],left_nodes=n['left_nodes'],right_nodes=n['right_nodes'],alias=n['alias'],result=result,loop_prefix_reads=loop_prefix,left_entries=visits,right_entries=lookups,bucket_backedges=outer,left_backedges=left,right_backedges=right,reads=count,raw=str(raw)))
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];assert c['result']==c['oracle']==n['result'] and c['reads']==n['reads']
  assert int(c['calls'])==int(c['pending'])+3
  assert sum(int(c[f'phase{i}_pending']) for i in (1,2,3))==int(c['pending'])
  backedges=sum(e[k] for k in ('bucket_backedges','left_backedges','right_backedges'))
  assert int(c['pending'])==backedges//int(c['quantum'])
  if c['quantum']=='1':assert [int(c[f'phase{i}_pending']) for i in (1,2,3)]==[e[k] for k in ('bucket_backedges','left_backedges','right_backedges')]
 assert rows('compiled/verdict.csv')==[{'cases':'806','errors':'0'}]
 measured=[];headers=None
 for r in rows('compiled/admission.csv'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert r['rc']=='0' and "('equal_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   failure=''
  else:
   assert int(r['rc'])<0;failure=next(l for l in log.splitlines() if 'too complex' in l or 'too large' in l or 'infinite loop' in l)
  text=read(f'shape-{q}.log');m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',text);assert m
  slots,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==3 and (remaining,cuts)==((0,3) if q else (3,0))
  if q:
   assert (slots,size,spills)==(32,256,26)
   found=dict((int(n),h) for n,h in re.findall(r'^phase,(\d+),(.+)$',text,re.M))
   if headers:assert headers==found
   headers=found
  selected=[c for c in cases if int(c['quantum'])==q]
  measured.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],map_bytes=r['map_bytes'],record_bytes=size,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q>0),independent_group=int(q==16),cases=len(selected),reads=sum(int(c['reads']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=failure,raw=str(raw)))
 boundaries=[]
 for phase,key,origin,saved,resume in [
  (1,'bucket_backedges','ops_equal.bb.18 -> ops_equal.bb.12','incremented bucket index; captured left bucket array and size; right hash pointer','read next left bucket'),
  (2,'left_backedges','ops_equal.bb.17 -> ops_equal.bb.14','already read next left entry; current bucket index; right bucket array, zero-exponent test and shift','read next left key; form right lookup bucket'),
  (3,'right_backedges','ops_equal.bb.16 -> ops_equal.bb.15','current mismatching right entry; captured left key and entry; bucket index and both hash parameters','read current right entry next field; compare following entry key')]:
  count=sum(e[key] for e in edges);assert count==sum(int(c[f'phase{phase}_pending']) for c in cases if c['quantum']=='1')
  boundaries.append(dict(phase=phase,source_edge=origin,header=headers[phase],loop_depth=phase,executed_backedges=count,cases=sum(e[key]>0 for e in edges),saved_state=saved,resume=resume,raw=str(raw)))
 sel=json.loads(read('selection.json'));priority=[dict(function='ops_equal',wk_run=sel['wk_run'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],original_admitted=int(sel['per_function']['admitted']),original_admission_gain=0,new_operations=0)]
 coverage=[]
 for category,predicate in [('true',lambda n:n['result']=='1'),('false',lambda n:n['result']=='0'),('equal_unique_sets',lambda n:n['kind']=='0'),('missing_key',lambda n:n['kind'] in ('1','2','3')),('duplicate_left',lambda n:n['kind']=='4'),('duplicate_right',lambda n:n['kind']=='5'),('count_mismatch',lambda n:n['kind']=='6'),('alias',lambda n:n['alias']=='1'),('empty_classification',lambda n:n['kind']=='8'),('inconsistent_count',lambda n:n['kind']=='9'),('collision',lambda n:n['kind'] in ('10','11')),('256_left_buckets',lambda n:n['left_bits']=='8'),('63_entries',lambda n:n['left_nodes']=='63')]:
  subset=[edges[int(n['id'])] for n in native if predicate(n)];assert subset
  coverage.append(dict(category=category,cases=len(subset),reads=sum(e['reads'] for e in subset),left_entries=sum(e['left_entries'] for e in subset),right_entries=sum(e['right_entries'] for e in subset),bucket_backedges=sum(e['bucket_backedges'] for e in subset),left_backedges=sum(e['left_backedges'] for e in subset),right_backedges=sum(e['right_backedges'] for e in subset),raw=str(raw)))
 for name,data in [('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('priority.csv',priority),('cases.csv',cases),('native.csv',native)]:
  with (HERE/name).open('w') as f:w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(json.dumps(dict(native_original_calls=len(native),comparisons=len(cases),reads=sum(int(c['reads']) for c in cases),pending=sum(int(c['pending']) for c in cases),errors=0,measured=measured)))
if __name__=='__main__':main()
