#!/usr/bin/env python3
"""Recover all three source backedges from the separate native read history."""
import argparse,csv,gzip,io,json,re
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000;SENTINEL=8;REC=32;OPS=64;PAIR=51664;FILTER=51784;NOTRACE=51832;FB=51880;NB=53928;NODES=55976;CAPACITY=257

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(name,data):
  with (HERE/name).open('w') as f:
   w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)>1000 and len(cases)==2*len(native)
 assert rows('compiled/verdict.csv')==[dict(cases=str(len(cases)),admitted='2',errors='0')]
 edges=[];sequences={}
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced_result']==n['expected'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3]
  assert identity==int(n['id']) and (result,count)==(int(n['result']),int(n['events']))
  events=[words[i:i+3] for i in range(3,len(words),3)];assert len(events)==count
  cursor=0;visited=[0,0];backedges=[0,0,0];entered=[0,0];sequence=[];ops_visited=skipped=hash_calls=0;last_index=int(n['current']);exit_kind=''
  def take(off,flags):
   nonlocal cursor
   e=events[cursor];cursor+=1;assert e[:2]==[off,flags],(identity,cursor,e,off,flags);return e[2]
  def classify(address):
   if not address:return True
   assert address in (BASE+FILTER,BASE+NOTRACE)
   tag='filter' if address==BASE+FILTER else 'notrace'
   count=take(address-BASE+16,16);assert count==int(n[tag+'_count'])
   if count:return False
   flags=take(address-BASE+24,16);assert flags==int(n[tag+'_flags']);return not flags&1
  def lookup(address,stage):
   entered[stage]+=1;physical=int(address==BASE+NOTRACE);tag='notrace' if physical else 'filter'
   bits=take(address-BASE,16);assert bits==int(n[tag+'_bits'])
   key=(((int(n['ip'])*7046029254386353131)&((1<<64)-1))>>(64-bits)) if bits else 0
   buckets=take(address-BASE+8,528);assert buckets==BASE+(NB if physical else FB)
   slot=buckets+key*8;i=0
   while True:
    entry=take(slot-BASE,528)
    if not entry:return False
    assert i<int(n[tag+'_nodes'])
    assert entry==BASE+NODES+physical*CAPACITY*32+32*((i*37)%CAPACITY)
    value=take(entry-BASE+16,16);i+=1;visited[stage]+=1
    if value==int(n['ip']):return True
    backedges[stage+1]+=1;sequence.append(stage+2);slot=entry
  ip=take(REC,16);assert ip==int(n['ip'])
  op=take(OPS+200*last_index+8,528)
  while op not in (0,BASE+SENTINEL):
   index=(op-BASE-OPS)//200;assert op==BASE+OPS+index*200 and index==last_index+1 and index<int(n['ops'])
   ops_visited+=1;trampoline=take(op-BASE+128,16);allowed=False
   if trampoline:
    hash_calls+=1;pair=take(op-BASE+80,528);assert pair in (BASE+PAIR,BASE+PAIR+40,BASE+PAIR+80)
    positive=take(pair-BASE+8,528);assert positive in (0,BASE+FILTER)
    if classify(positive) or lookup(positive,0):
     exclusion=take(pair-BASE,528);assert exclusion in (0,BASE+FILTER,BASE+NOTRACE)
     allowed=classify(exclusion) or not lookup(exclusion,1)
   else:skipped+=1
   if allowed:assert result==op;exit_kind='match';break
   last_index=index;op=take(op-BASE+8,528)
   # The actual outer edge is conditional: terminal next pointers do not cut.
   if op not in (0,BASE+SENTINEL):backedges[0]+=1;sequence.append(1)
  else:
   assert result==0;exit_kind='sentinel' if op else 'null'
   assert op==(BASE+SENTINEL if n['sentinel']=='1' else 0)
  assert cursor==count and not any(e[1]&256 for e in events)
  sequences[identity]=sequence
  edges.append(dict(id=identity,kind=n['kind'],current=n['current'],ops=n['ops'],sentinel=n['sentinel'],ip=n['ip'],filter_nodes=n['filter_nodes'],notrace_nodes=n['notrace_nodes'],filter_count=n['filter_count'],filter_flags=n['filter_flags'],filter_null=n['filter_null'],notrace_null=n['notrace_null'],result=result,reads=count,ops_visited=ops_visited,no_trampoline=skipped,hash_calls=hash_calls,positive_entered=entered[0],exclusion_entered=entered[1],positive_visited=visited[0],exclusion_visited=visited[1],outer_backedges=backedges[0],positive_backedges=backedges[1],exclusion_backedges=backedges[2],exit_kind=exit_kind,raw=str(raw)))
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];q=int(c['quantum']);sequence=sequences[int(c['id'])];expected=Counter(sequence[q-1::q])
  assert c['result']==c['oracle']==n['result'] and c['events']==n['events']
  assert int(c['pending'])==len(sequence)//q and int(c['calls'])==int(c['pending'])+3
  assert [int(c[f'phase{i}']) for i in (1,2,3)]==[expected[i] for i in (1,2,3)]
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
  cells,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==3 and (remaining,cuts)==((0,3) if q else (3,0))
  if q:
   assert (cells,size,spills)==(25,200,19)
   found=dict((int(n),h) for n,h in re.findall(r'^phase,(\d+),(.+)$',text,re.M));assert found=={1:'ftrace_find_tramp_ops_next.bb.1',2:'hash_contains_ip.bb.4.i',3:'hash_contains_ip.bb.10.i'}
   if headers:assert headers==found
   headers=found
  selected=[c for c in cases if int(c['quantum'])==q]
  measured.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],map_bytes=r['map_bytes'],record_bytes=size,spills=spills,source_loops=loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q>0),independent_group=int(q==16),cases=len(selected),reads=sum(int(c['events']) for c in selected),writes=0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 boundaries=[]
 for phase,origin,key,saved,resume in [(1,'ftrace_find_tramp_ops_next.bb.2 -> ftrace_find_tramp_ops_next.bb.1','outer_backedges','already loaded next ops %24; assign PHI %16; preserve sampled query %8','read saved next ops trampoline; do not read prior next link again'),(2,'hash_contains_ip.bb.5.i -> hash_contains_ip.bb.4.i','positive_backedges','mismatching entry %63 as next-link address; PHI %60; ops %16 query %8 and pair %31','read mismatching entry next link; compare next entry; positive exhaustion returns to outer advancement'),(3,'hash_contains_ip.bb.11.i -> hash_contains_ip.bb.10.i','exclusion_backedges','mismatching exclusion entry %99 as next-link address; PHI %96; ops query pair and source exit values','read mismatching entry next link; absence accepts saved ops; hit resumes outer advancement')]:
  count=sum(e[key] for e in edges);assert count==sum(int(c[f'phase{phase}']) for c in cases if c['quantum']=='1')
  boundaries.append(dict(phase=phase,source_edge=origin,header=headers[phase],executed_backedges=count,cases=sum(e[key]>0 for e in edges),saved_state=saved,resume=resume,source_writes=0,raw=str(raw)))
 coverage=[]
 for category,predicate in [('null_exit',lambda e:e['exit_kind']=='null'),('sentinel_exit',lambda e:e['exit_kind']=='sentinel'),('match',lambda e:e['exit_kind']=='match'),('advance_current',lambda e:int(e['current'])>0),('no_trampoline',lambda e:e['no_trampoline']>0),('both_hashes',lambda e:e['positive_entered'] and e['exclusion_entered']),('serial_candidates',lambda e:e['hash_calls']>1),('three_backedges',lambda e:e['outer_backedges'] and e['positive_backedges'] and e['exclusion_backedges']),('null_hash',lambda e:e['filter_null']=='1' or e['notrace_null']=='1'),('count_one_long_chain',lambda e:e['filter_count']=='1' and int(e['filter_nodes'])>1),('zero_count_modified',lambda e:e['filter_count']=='0' and int(e['filter_flags'])&1),('257_nodes',lambda e:e['filter_nodes']=='257'),('257_successors',lambda e:e['ops']=='258'),('duplicate_keys',lambda e:e['kind']=='5')]:
  subset=[e for e in edges if predicate(e)];assert subset,category
  coverage.append(dict(category=category,cases=len(subset),reads=sum(e['reads'] for e in subset),outer_backedges=sum(e['outer_backedges'] for e in subset),positive_backedges=sum(e['positive_backedges'] for e in subset),exclusion_backedges=sum(e['exclusion_backedges'] for e in subset),matches=sum(bool(e['result']) for e in subset),raw=str(raw)))
 layout=read('source-layout-reduction.log');assert all(f'layout,{name},{size}' in layout for name,size in [('dyn_ftrace',16),('ftrace_ops',200),('ftrace_ops_hash',40),('ftrace_hash',48),('ftrace_func_entry',32),('hlist_node',16)])
 sel=json.loads(read('selection.json'))
 priority=[dict(function='ftrace_find_tramp_ops_next',wk_run=sel['wk_run'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],original_admitted=int(sel['per_function']['admitted']),original_admission_gain=0,new_operations=0)]
 for name,data in [('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('priority.csv',priority),('native.csv',native),('cases.csv',cases)]:write(name,data)
 print(json.dumps(dict(original_native_calls=len(native),compiled_comparisons=len(cases),reads=sum(m['reads'] for m in measured),backedges=[sum(e[k] for e in edges) for k in ('outer_backedges','positive_backedges','exclusion_backedges')],errors=0,measured=measured)))
if __name__=='__main__':main()
