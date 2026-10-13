#!/usr/bin/env python3
"""Recover selected name-list and ordered comparisons from original reads."""
import argparse,csv,gzip,io,json,re
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000;SUPPLIER=64;SUPPLY=4160;DESC=[8256,8384];QUERY=[8512,8576];ARRAY=[8640,10696];NAMES=[12752,29200]

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(name,data):
  with (HERE/name).open('w') as f:w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==650 and len(cases)==1300
 assert rows('compiled/verdict.csv')==[dict(cases='1300',admitted='2',errors='0')]
 edges=[];sequences=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced_result']==n['expected'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3]
  assert identity==int(n['id']) and (result,count)==(int(n['result']),int(n['events']))
  events=[words[i:i+3] for i in range(3,len(words),3)];assert len(events)==count
  cursor=0;sequence=[];visited=0;found=-1;model=0;selected=-1;reason='no_lists'
  def take(off,flags):
   nonlocal cursor
   e=events[cursor];cursor+=1;assert e[:2]==[off,flags],(identity,cursor,e,off,flags);return e[2]
  mode=int(n['mode']);pointer=take(SUPPLY+24,528);assert pointer==(BASE+ARRAY[0] if mode&1 else 0)
  if pointer:selected=0
  else:
   pointer=take(SUPPLIER+8,528);assert pointer==(BASE+ARRAY[1] if mode&2 else 0)
   if pointer:selected=1
  if selected>=0:
   descriptor=take(SUPPLIER if selected==0 else SUPPLY,528);assert descriptor==BASE+DESC[selected]
   query=take(DESC[selected],528);assert query==(0 if n['null_name']=='1' else BASE+QUERY[selected]);reason='null_selected_name'
   if query:
    count=take(SUPPLY+32 if selected==0 else SUPPLIER+16,16);assert count==int(n['from_count' if selected==0 else 'to_count']);reason='miss'
    hit=int(n['from_hit' if selected==0 else 'to_hit'])
    for i in range(count):
     visited+=1;equal_name=i==hit or (n['duplicate']=='1' and i+1==count and hit>=0)
     name=take(ARRAY[selected]+8*i,528)
     assert name==BASE+(QUERY[selected] if equal_name and n['alias_name']=='1' else NAMES[selected]+64*i)
     j=0
     while True:
      # Keep strcmp's source operand order; reverse mode reads candidate first.
      if selected==0:a=take(QUERY[0]+j,2);b=take(name-BASE+j,2)
      else:b=take(name-BASE+j,2);a=take(QUERY[1]+j,2)
      assert a==(ord('a')+(j+selected)%23 if j<int(n['length']) else 0)
      if a!=b:break
      if not a:model=1;found=i;reason='match';break
      sequence.append(2 if selected==0 else 4);j+=1
     if model:break
     if i+1<count:sequence.append(1 if selected==0 else 3)
  assert cursor==len(events) and model==result and not any(e[1]&256 for e in events)
  counts=Counter(sequence);sequences.append(sequence)
  edges.append(dict(id=identity,kind=n['kind'],mode=mode,from_count=n['from_count'],to_count=n['to_count'],length=n['length'],from_hit=n['from_hit'],to_hit=n['to_hit'],null_name=n['null_name'],prefix=n['prefix'],duplicate=n['duplicate'],alias_name=n['alias_name'],null_unused_desc=n['null_unused_desc'],result=result,reads=len(events),selected='none' if selected<0 else ['from','to'][selected],visited=visited,first_match=found,from_array_backedges=counts[1],from_string_backedges=counts[2],to_array_backedges=counts[3],to_string_backedges=counts[4],reason=reason,raw=str(raw)))
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];sequence=sequences[int(c['id'])];q=int(c['quantum'])
  assert c['result']==c['oracle']==n['result'] and c['events']==n['events']
  expected=Counter(sequence[q-1::q]);assert int(c['pending'])==len(sequence)//q and int(c['calls'])==int(c['pending'])+3
  assert tuple(int(c[f'phase{i}']) for i in (1,2,3,4))==tuple(expected[i] for i in (1,2,3,4))
 measured=[];headers=None
 for r in rows('compiled/admission.csv'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert r['rc']=='0' and "('supply_step') is safe for any args" in log and "('probe_read') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(r['rc'])<0;rejection=next(l for l in log.splitlines() if 'infinite loop' in l or 'too complex' in l or 'too large' in l)
  text=read(f'shape-{q}.log');m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',text);assert m
  cells,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==4 and (remaining,cuts)==((0,4) if q else (4,0))
  if q:
   assert (cells,size,spills)==(49,392,43);found=dict((int(n),h) for n,h in re.findall(r'^phase,(\d+),(.+)$',text,re.M))
   assert found=={1:'__power_supply_is_supplied_by.bb.5',2:'strcmp.bb.1.i1',3:'__power_supply_is_supplied_by.bb.9',4:'strcmp.bb.1.i'}
   if headers:assert headers==found
   headers=found
  selected=[c for c in cases if int(c['quantum'])==q]
  measured.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],map_bytes=r['map_bytes'],record_bytes=size,spills=spills,source_loops=loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q>0),independent_group=int(q==16),cases=len(selected),reads=sum(int(c['events']) for c in selected),writes=0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 boundaries=[]
 for phase,origin,key,saved,resume in [
  (1,'__power_supply_is_supplied_by.bb.4 -> __power_supply_is_supplied_by.bb.5','from_array_backedges','next signed index %28 and sign-extended %29; from array %10/query %22/count %26','PHIs %31/%32 take next index; load next from candidate'),
  (2,'strcmp.bb.3.i3 -> strcmp.bb.1.i1','from_string_backedges','advanced query/candidate %49/%48; original query %22; from index and bound','PHIs %37/%38 take advanced cursors; read query then candidate'),
  (3,'__power_supply_is_supplied_by.bb.8 -> __power_supply_is_supplied_by.bb.9','to_array_backedges','next signed index %64 and sign-extended %65; to array %15/query %58/count %62','PHIs %67/%68 take next index; load next to candidate'),
  (4,'strcmp.bb.3.i -> strcmp.bb.1.i','to_string_backedges','advanced candidate/query %85/%84; original query %58; to index and bound','PHIs %73/%74 take advanced cursors; read candidate then query')]:
  count=sum(e[key] for e in edges);assert count==sum(int(c[f'phase{phase}']) for c in cases if c['quantum']=='1')
  boundaries.append(dict(phase=phase,source_edge=origin,header=headers[phase],executed_backedges=count,cases=sum(e[key]>0 for e in edges),saved_state=saved,resume=resume,source_writes=0,raw=str(raw)))
 coverage=[]
 for category,predicate in [('from_only',lambda e:e['mode']==1),('to_only',lambda e:e['mode']==2),('both_lists',lambda e:e['mode']==3),('from_miss_ignored_to_match',lambda e:e['mode']==3 and e['from_hit']=='-1' and int(e['to_hit'])>=0 and e['null_name']=='0'),('from_match_ignored_to_miss',lambda e:e['mode']==3 and int(e['from_hit'])>=0 and e['to_hit']=='-1' and e['null_name']=='0'),('no_lists',lambda e:e['mode']==0),('null_selected_name',lambda e:e['reason']=='null_selected_name'),('long_common_prefix',lambda e:e['prefix']=='1'),('duplicate_names',lambda e:e['duplicate']=='1'),('aliased_name',lambda e:e['alias_name']=='1'),('null_unused_descriptor',lambda e:e['null_unused_desc']=='1'),('257_names',lambda e:e['from_count']=='257')]:
  subset=[e for e in edges if predicate(e)];assert subset
  coverage.append(dict(category=category,cases=len(subset),reads=sum(e['reads'] for e in subset),from_array_backedges=sum(e['from_array_backedges'] for e in subset),from_string_backedges=sum(e['from_string_backedges'] for e in subset),to_array_backedges=sum(e['to_array_backedges'] for e in subset),to_string_backedges=sum(e['to_string_backedges'] for e in subset),positive=sum(e['result'] for e in subset),raw=str(raw)))
 layout=read('source-layout-reduction.log');assert 'layout,power_supply,720' in layout and 'layout,power_supply_desc,80' in layout
 sel=json.loads(read('selection.json'));priority=[dict(function='__power_supply_is_supplied_by',wk_run=sel['wk_run'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],original_admitted=int(sel['per_function']['admitted']),original_admission_gain=0,new_operations=0)]
 for name,data in [('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('priority.csv',priority),('native.csv',native),('cases.csv',cases)]:write(name,data)
 print(json.dumps(dict(original_native_calls=len(native),compiled_comparisons=len(cases),reads=sum(m['reads'] for m in measured),errors=0,measured=measured)))
if __name__=='__main__':main()
