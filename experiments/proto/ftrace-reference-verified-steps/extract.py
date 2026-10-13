#!/usr/bin/env python3
"""Check serial positive/exclusion searches against original ordered reads."""
import argparse,csv,gzip,io,json,re
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000;OPS=64;PAIR=320;FILTER=384;NOTRACE=448;NODES=4608;CAPACITY=257

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(name,data):
  with (HERE/name).open('w') as f:
   w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==1767 and len(cases)==3534
 assert rows('compiled/verdict.csv')==[dict(cases='3534',admitted='2',errors='0')]
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced_result']==n['expected'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3]
  assert identity==int(n['id']) and (result,count)==(int(n['result']),int(n['events']))
  events=[words[i:i+3] for i in range(3,len(words),3)];assert len(events)==count
  cursor=0;visited=[0,0];backedges=[0,0];entered=[0,0];exclusion_start=-1
  def take(off,flags):
   nonlocal cursor
   e=events[cursor];cursor+=1;assert e[:2]==[off,flags],(identity,cursor,e,off,flags);return e[2]
  def classify(address):
   if not address:return True
   physical=0 if address==BASE+FILTER else 1
   assert address==BASE+(FILTER if physical==0 else NOTRACE)
   tag='filter' if physical==0 else 'notrace'
   count=take(address-BASE+16,16);assert count==int(n[tag+'_count'])
   if count:return False
   flags=take(address-BASE+24,16);assert flags==int(n[tag+'_flags']);return not flags&1
  def lookup(address,stage):
   entered[stage]=1
   physical=0 if address==BASE+FILTER else 1
   assert address==BASE+(FILTER if physical==0 else NOTRACE)
   tag='filter' if physical==0 else 'notrace'
   bits=take(address-BASE,16);assert bits==int(n[tag+'_bits'])
   key=(((int(n['ip'])*7046029254386353131)&((1<<64)-1))>>(64-bits)) if bits else 0
   buckets=take(address-BASE+8,528);assert buckets==BASE+(512 if physical==0 else 2560)
   slot=buckets+key*8
   while True:
    entry=take(slot-BASE,528)
    if not entry:return 0
    i=visited[stage];assert i<int(n[tag+'_nodes'])
    assert entry==BASE+NODES+physical*CAPACITY*32+32*((i*37)%CAPACITY)
    value=take(entry-BASE+16,16);visited[stage]+=1
    if value==int(n['ip']):return entry
    backedges[stage]+=1;slot=entry
  flags=take(OPS+16,16);assert flags==int(n['enabled']);reason='disabled';model=0
  if flags&1:
   pair=take(OPS+80,528);assert pair==BASE+PAIR
   filter_address=take(PAIR+8,528);assert filter_address==(0 if n['filter_null']=='1' else BASE+FILTER)
   filter_empty=classify(filter_address);trace_all=False
   if filter_empty:
    notrace=take(PAIR,528)
    expected_address=BASE+(FILTER if n['alias']=='1' else NOTRACE)
    assert notrace==(0 if n['notrace_null']=='1' else expected_address)
    trace_all=classify(notrace)
    if not trace_all and filter_address:assert classify(filter_address)
   if trace_all:model=1;reason='traces_all'
   else:
    positive=0 if filter_empty else lookup(filter_address,0)
    if not filter_empty and not positive:reason='filter_miss'
    else:
     exclusion_start=cursor
     notrace=take(PAIR,528);expected_address=BASE+(FILTER if n['alias']=='1' else NOTRACE)
     assert notrace==(0 if n['notrace_null']=='1' else expected_address)
     exclusion=0 if classify(notrace) else lookup(notrace,1)
     model=int(not exclusion);reason='excluded' if exclusion else 'allowed'
  assert cursor==count and model==result and not any(e[1]&256 for e in events)
  edges.append(dict(id=identity,kind=n['kind'],enabled=n['enabled'],ip=n['ip'],filter_nodes=n['filter_nodes'],notrace_nodes=n['notrace_nodes'],filter_count=n['filter_count'],notrace_count=n['notrace_count'],filter_flags=n['filter_flags'],notrace_flags=n['notrace_flags'],filter_null=n['filter_null'],notrace_null=n['notrace_null'],alias=n['alias'],gated_null=n['gated_null'],result=result,reads=count,positive_entered=entered[0],exclusion_entered=entered[1],positive_visited=visited[0],exclusion_visited=visited[1],positive_backedges=backedges[0],exclusion_backedges=backedges[1],exclusion_start=exclusion_start,reason=reason,raw=str(raw)))
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];q=int(c['quantum'])
  assert c['result']==c['oracle']==n['result'] and c['events']==n['events']
  sequence=[1]*e['positive_backedges']+[2]*e['exclusion_backedges'];expected=Counter(sequence[q-1::q])
  assert int(c['pending'])==len(sequence)//q and int(c['calls'])==int(c['pending'])+3
  assert (int(c['phase1']),int(c['phase2']))==(expected[1],expected[2])
 measured=[];headers=None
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
  cells,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==2 and (remaining,cuts)==((0,2) if q else (2,0))
  if q:
   assert (cells,size,spills)==(22,176,16)
   found=dict((int(n),h) for n,h in re.findall(r'^phase,(\d+),(.+)$',text,re.M));assert found=={1:'ops_references_ip.bb.11',2:'ftrace_lookup_ip.bb.4.i'}
   if headers:assert headers==found
   headers=found
  selected=[c for c in cases if int(c['quantum'])==q]
  measured.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],map_bytes=r['map_bytes'],record_bytes=size,spills=spills,source_loops=loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q>0),independent_group=int(q==16),cases=len(selected),reads=sum(int(c['events']) for c in selected),writes=0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 boundaries=[]
 for phase,origin,key,saved in [(1,'ops_references_ip.bb.12 -> ops_references_ip.bb.11','positive_backedges','mismatching current entry %66 as next-link address in PHI %63; original query %5 and hash pair %14'),(2,'ftrace_lookup_ip.bb.5.i -> ftrace_lookup_ip.bb.4.i','exclusion_backedges','mismatching current entry %102 as next-link address in PHI %99; original query %5; source exit PHIs')]:
  count=sum(e[key] for e in edges);assert count==sum(int(c[f'phase{phase}']) for c in cases if c['quantum']=='1')
  boundaries.append(dict(phase=phase,source_edge=origin,header=headers[phase],executed_backedges=count,cases=sum(e[key]>0 for e in edges),saved_state=saved,resume='read saved entry next link; then compare the next non-NULL entry IP',source_writes=0,raw=str(raw)))
 coverage=[]
 for category,predicate in [('disabled',lambda e:e['reason']=='disabled'),('traces_all',lambda e:e['reason']=='traces_all'),('filter_miss',lambda e:e['reason']=='filter_miss'),('excluded',lambda e:e['reason']=='excluded'),('allowed',lambda e:e['reason']=='allowed'),('both_walks',lambda e:e['positive_entered'] and e['exclusion_entered']),('same_hash',lambda e:e['alias']=='1'),('null_hash',lambda e:e['filter_null']=='1' or e['notrace_null']=='1'),('count_one_long_chain',lambda e:e['filter_count']=='1' and int(e['filter_nodes'])>1),('zero_count_modified',lambda e:e['filter_count']=='0' and int(e['filter_flags'])&1),('257_nodes',lambda e:e['filter_nodes']=='257'),('duplicate_keys',lambda e:e['kind']=='4'),('gated_null_pair',lambda e:e['gated_null']=='1')]:
  subset=[e for e in edges if predicate(e)];assert subset
  coverage.append(dict(category=category,cases=len(subset),reads=sum(e['reads'] for e in subset),positive_backedges=sum(e['positive_backedges'] for e in subset),exclusion_backedges=sum(e['exclusion_backedges'] for e in subset),positive=sum(e['result'] for e in subset),raw=str(raw)))
 layout=read('source-layout-reduction.log');assert all(f'layout,{name},{size}' in layout for name,size in [('ftrace_ops',200),('ftrace_ops_hash',40),('ftrace_hash',48),('ftrace_func_entry',32),('hlist_node',16)])
 sel=json.loads(read('selection.json'))
 priority=[dict(function='ops_references_ip',wk_run=sel['wk_run'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],original_admitted=int(sel['per_function']['admitted']),original_admission_gain=0,new_operations=0)]
 for name,data in [('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('priority.csv',priority),('native.csv',native),('cases.csv',cases)]:write(name,data)
 print(json.dumps(dict(original_native_calls=len(native),compiled_comparisons=len(cases),reads=sum(m['reads'] for m in measured),positive_backedges=sum(e['positive_backedges'] for e in edges),exclusion_backedges=sum(e['exclusion_backedges'] for e in edges),errors=0,measured=measured)))
if __name__=='__main__':main()
