#!/usr/bin/env python3
"""Extract counted byte-search exits and their exact returning edge."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(name,data):
  with (HERE/name).open('w') as f:w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==1004 and len(cases)==2008
 assert rows('compiled/verdict.csv')==[dict(cases='2008',admitted='2',errors='0')]
 exits=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced_result']==n['model'] and n['errors']==n['input_errors']=='0'
  w=list(map(int,line.split()));identity,result,count=w[:3];assert identity==int(n['id']) and result==int(n['result']) and count==int(n['reads'])
  events=[w[i:i+2] for i in range(3,len(w),2)];assert len(events)==count
  limit,start,target=int(n['count']),int(n['start']),int(n['target'])&255
  assert count<=limit
  for i,e in enumerate(events):
   assert e[0]==start+i and 0<=e[1]<=255
   if i+1<count:assert e[1] and e[1]!=target
  if not events:assert limit==0 and result==0;reason='count';backedges=0
  elif events[-1][1]==target:
   assert result==BASE+start+count-1;reason='matching_nul' if target==0 else 'match';backedges=count-1
  elif events[-1][1]==0:
   assert result==0;reason='nul_miss';backedges=count-1
  else:
   assert result==0 and count==limit;reason='count';backedges=count
  exits.append(dict(id=identity,count=limit,start=start,target=int(n['target']),target_byte=target,reads=count,result=result,exit=reason,backedges=backedges,raw=str(raw)))
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=exits[int(c['id'])];assert c['result']==c['oracle']==n['result'] and c['reads']==n['reads']
  assert int(c['calls'])==int(c['pending'])+3 and int(c['pending'])==e['backedges']//int(c['quantum'])
 measured=[];header=None
 for r in rows('compiled/admission.csv'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert r['rc']=='0' and "('search_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(r['rc'])<0;rejection=next(l for l in log.splitlines() if 'too complex' in l or 'too large' in l or 'infinite loop' in l)
  text=read(f'shape-{q}.log');m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',text);assert m
  cells,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0))
  if q:
   assert (cells,size,spills)==(17,136,11)
   edge=re.search(r'^source_edge,([^,]+),(.+)$',text,re.M);assert edge
   if header:assert header==edge.groups()
   header=edge.groups()
  selected=[c for c in cases if int(c['quantum'])==q]
  measured.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],map_bytes=r['map_bytes'],record_bytes=size,spills=spills,source_loops=loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q>0),independent_group=int(q==16),cases=len(selected),reads=sum(int(c['reads']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 boundaries=[dict(phase=1,latch=header[0],header=header[1],condition='byte differs from target and is not NUL; remaining count may now be zero',saved='pointer plus one; full 64-bit count minus one; truncated target byte; conservative cross-block/PHI values',resume='decrement/check saved count first; read next byte only if the pre-decrement count is nonzero',executed_backedges=sum(e['backedges'] for e in exits),raw=str(raw))]
 coverage=[]
 for category,predicate in [('match',lambda e:e['exit']=='match'),('matching_nul',lambda e:e['exit']=='matching_nul'),('nul_miss',lambda e:e['exit']=='nul_miss'),('count_exit',lambda e:e['exit']=='count'),('zero_count',lambda e:e['count']==0),('wide_count',lambda e:e['count']>0xffffffff),('negative_target',lambda e:e['target']<0),('target_above_byte',lambda e:e['target']>255),('count_exit_after_read',lambda e:e['exit']=='count' and e['reads']>0),('2049_reads',lambda e:e['reads']==2049)]:
  subset=[e for e in exits if predicate(e)];assert subset
  coverage.append(dict(category=category,cases=len(subset),reads=sum(e['reads'] for e in subset),backedges=sum(e['backedges'] for e in subset),raw=str(raw)))
 sel=json.loads(read('selection.json'));priority=[dict(function='strnchr',wk_run=sel['wk_run'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],original_admitted=int(sel['per_function']['admitted']),original_admission_gain=0,new_operations=0)]
 for name,data in [('measurements.csv',measured),('boundaries.csv',boundaries),('exits.csv',exits),('coverage.csv',coverage),('priority.csv',priority),('native.csv',native),('cases.csv',cases)]:write(name,data)
 print(json.dumps(dict(original_native_calls=len(native),compiled_comparisons=len(cases),reads=sum(int(c['reads']) for c in cases),pending=sum(int(c['pending']) for c in cases),errors=0,measured=measured)))
if __name__=='__main__':main()
