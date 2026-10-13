#!/usr/bin/env python3
"""Check indexed-hint precedence and variable-stride fallback reads."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000;PACKET=64;FIRST=80

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(name,data):
  with (HERE/name).open('w') as f:w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==381 and len(cases)==762
 assert rows('compiled/verdict.csv')==[dict(cases='762',admitted='2',errors='0')]
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced_result']==n['expected'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(n['id']) and (result,count)==(int(n['result']),int(n['events']))
  events=[words[i:i+3] for i in range(3,len(words),3)];assert len(events)==count
  total=int(n['records']);profile=int(n['profile']);ids=int(n['ids']);query=int(n['query'])
  pages=[2 if profile==0 else i%5 if profile==1 else (total-i)%5 for i in range(total)]
  cpus=[i if ids==0 else 2*i+1 if ids==1 else total-1-i if ids==2 else 2 if i==1 else i for i in range(total)]
  offsets=[];end=FIRST
  for count in pages:offsets.append(end);end+=16+8*count
  cursor=0;backedges=visited=0;model=0;fast=0;hint_read=0;hint=-1;selected=-1
  def take(off,flags):
   nonlocal cursor
   e=events[cursor];cursor+=1;assert e[:2]==[off,flags],(identity,cursor,e,off,flags);return e[2]
  if n['null_packet']=='0':
   assert take(PACKET,8)==total
   if total:
    span=take(PACKET+8,16);assert span==(FIRST if n['short_end']=='1' else end)-PACKET
    assert take(FIRST+4,8)==pages[0];hint=FIRST+(16+8*pages[0])*query
    if hint<PACKET+span:
     hint_read=1;value=take(hint,8)
     physical=next(i for i,off in enumerate(offsets) if off<=hint<off+16+8*pages[i]);relative=hint-offsets[physical]
     if relative==0:expected=cpus[physical]
     elif relative==8:expected=0xdead0000+physical*4096
     else:
      assert relative>=16 and relative%8==0
      expected=0xbeef0000+(physical*16+(relative-16)//8)*4096
     assert value==expected
     if value==query:fast=1;selected=physical;model=BASE+hint
    if not fast:
     for i,off in enumerate(offsets):
      visited+=1;value=take(off,8);assert value==cpus[i]
      if value==query:model=BASE+off;selected=i;break
      # Original post-expression reads the last size even on exhaustion.
      assert take(off+4,8)==pages[i]
      if i+1<total:backedges+=1
  assert cursor==len(events) and model==result and not any(e[1]&256 for e in events)
  first_match=next((i for i,v in enumerate(cpus) if v==query),-1)
  edges.append(dict(id=identity,kind=n['kind'],records=total,profile=profile,ids=ids,query=query,null_packet=n['null_packet'],short_end=n['short_end'],result=result,reads=len(events),hint_offset=hint,hint_read=hint_read,fast=fast,visited=visited,backedges=backedges,selected=selected,first_matching_record=first_match,hint_precedes_linear_result=int(fast and selected!=first_match),raw=str(raw)))
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];q=int(c['quantum'])
  assert c['result']==c['oracle']==n['result'] and c['events']==n['events']
  assert int(c['pending'])==e['backedges']//q==int(c['phase1']) and int(c['calls'])==int(c['pending'])+3
 measured=[];headers=None
 for r in rows('compiled/admission.csv'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert r['rc']=='0' and "('descriptor_step') is safe for any args" in log and "('probe_read') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(r['rc'])<0;rejection=next(l for l in log.splitlines() if 'infinite loop' in l or 'too complex' in l or 'too large' in l)
  text=read(f'shape-{q}.log');m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',text);assert m
  cells,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0))
  if q:
   assert (cells,size,spills)==(18,144,12);found=dict((int(n),h) for n,h in re.findall(r'^phase,(\d+),(.+)$',text,re.M));assert found=={1:'ring_buffer_desc.bb.5'}
   if headers:assert headers==found
   headers=found
  selected=[c for c in cases if int(c['quantum'])==q]
  measured.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],map_bytes=r['map_bytes'],record_bytes=size,spills=spills,source_loops=loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q>0),independent_group=int(q==16),cases=len(selected),reads=sum(int(c['events']) for c in selected),writes=0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 count=sum(e['backedges'] for e in edges)
 boundaries=[dict(phase=1,source_edge='ring_buffer_desc.bb.6 -> ring_buffer_desc.bb.5',header=headers[1],executed_backedges=count,cases=sum(e['backedges']>0 for e in edges),saved_state='next record %47 after current nr_page_va read and 16+8*n advance; next index %39; cached count %10 and query %6',resume='PHIs %33/%34 take saved index/record; read next CPU; do not repeat initial indexed hint or reuse first record stride',source_writes=0,raw=str(raw))]
 coverage=[]
 for category,predicate in [('fast_hint',lambda e:e['fast']==1),('fallback_found',lambda e:e['fast']==0 and e['result']!=0),('missing',lambda e:e['result']==0),('variable_sizes',lambda e:e['profile']!=0),('sparse_cpu_ids',lambda e:e['ids']==1),('reversed_cpu_ids',lambda e:e['ids']==2),('duplicate_cpu_ids',lambda e:e['ids']==3),('hint_beats_first_linear_match',lambda e:e['hint_precedes_linear_result']==1),('short_end_diagnostic',lambda e:e['short_end']=='1'),('null_packet',lambda e:e['null_packet']=='1'),('empty_packet',lambda e:e['records']==0),('257_records',lambda e:e['records']==257),('large_query',lambda e:e['query']==2147483647)]:
  subset=[e for e in edges if predicate(e)];assert subset
  coverage.append(dict(category=category,cases=len(subset),reads=sum(e['reads'] for e in subset),backedges=sum(e['backedges'] for e in subset),positive=sum(e['result']!=0 for e in subset),raw=str(raw)))
 layout=read('source-layout-reduction.log');assert 'layout,trace_buffer_desc,16' in layout and 'layout,ring_buffer_desc,16' in layout
 sel=json.loads(read('selection.json'));priority=[dict(function='ring_buffer_desc',wk_run=sel['wk_run'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],original_admitted=int(sel['per_function']['admitted']),original_admission_gain=0,new_operations=0)]
 for name,data in [('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('priority.csv',priority),('native.csv',native),('cases.csv',cases)]:write(name,data)
 print(json.dumps(dict(original_native_calls=len(native),compiled_comparisons=len(cases),reads=sum(m['reads'] for m in measured),backedges=count,errors=0,measured=measured)))
if __name__=='__main__':main()
