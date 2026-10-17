#!/usr/bin/env python3
"""Check unit identities, CPU reads and source list edges against native history."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000;QUERY=64;HEAD=1536+80;UNIT=2048;OTHER_UNIT=2560;EVENTS=4096

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(name,data):
  with (HERE/name).open('w') as f:
   w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==2083 and len(cases)==4166
 assert rows('compiled/verdict.csv')==[dict(cases='4166',admitted='2',errors='0')]
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced_result']==n['expected'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3]
  assert identity==int(n['id']) and (result,count)==(int(n['result']),int(n['events']))
  events=[words[i:i+3] for i in range(3,len(words),3)];assert len(events)==count
  cursor=visited=backedges=different=null_units=same_units=cpu_reads=0;witness=-1;reason='nonexclusive'
  def take(off,flags):
   nonlocal cursor
   e=events[cursor];cursor+=1;assert e[:2]==[off,flags],(identity,cursor,e,off,flags);return e[2]
  unit=take(QUERY+152,528);assert unit==BASE+UNIT
  caps=take(UNIT+92,8);assert caps==int(n['capabilities'])
  if caps&16:
   assert n['null_context']=='0';node=take(HEAD,528);reason='no_conflict'
   for i in range(int(n['events_count'])):
    at=QUERY if i==int(n['self_at']) else EVENTS+1304*((i*37)%257)
    assert node==BASE+at;visited+=1
    candidate_unit=take(at+152,528);assert candidate_unit in (0,BASE+UNIT,BASE+OTHER_UNIT)
    if candidate_unit==unit:
     same_units+=1;candidate=take(at+668,8);query=take(QUERY+668,8);cpu_reads+=2
     assert query==int(n['cpu'])&0xffffffff
     if candidate==query or candidate==0xffffffff or query==0xffffffff:
      witness=i;assert result==0
      reason='same_cpu' if candidate==query else 'candidate_wildcard' if candidate==0xffffffff else 'query_wildcard';break
    else:
     different+=1;null_units+=candidate_unit==0
    node=take(at,528)
    if node!=BASE+HEAD:backedges+=1
   else:assert node==BASE+HEAD and result==1
  else:assert result==1 and count==2
  assert cursor==count and not any(e[1]&256 for e in events)
  edges.append(dict(id=identity,kind=n['kind'],capabilities=n['capabilities'],cpu=n['cpu'],null_context=n['null_context'],self_at=n['self_at'],events_count=n['events_count'],result=result,reads=count,visited=visited,backedges=backedges,different_units=different,null_units=null_units,same_units=same_units,cpu_reads=cpu_reads,witness=witness,reason=reason,raw=str(raw)))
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
  if q:assert (cells,size,spills)==(16,128,10) and 'phase,1,exclusive_event_installable.bb.3' in text
  selected=[c for c in cases if int(c['quantum'])==q]
  measured.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],map_bytes=r['map_bytes'],record_bytes=size,spills=spills,source_loops=loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q>0),independent_group=int(q==16),cases=len(selected),reads=sum(int(c['events']) for c in selected),writes=0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 total=sum(e['backedges'] for e in edges);assert total==sum(int(c['phase1']) for c in cases if c['quantum']=='1')
 boundaries=[dict(phase=1,source_edge='exclusive_event_installable.bb.5 -> exclusive_event_installable.bb.3',header='exclusive_event_installable.bb.3',executed_backedges=total,cases=sum(e['backedges']>0 for e in edges),saved_state='already loaded next event %43 assigned to PHI %23; sampled query unit %10 list head %17 and query CPU address %22',resume='read saved next event unit; matching unit reads candidate CPU then query CPU again; do not reread prior link or unit capabilities',source_writes=0,raw=str(raw))]
 coverage=[]
 for category,predicate in [('nonexclusive',lambda e:e['reason']=='nonexclusive'),('null_context',lambda e:e['null_context']=='1'),('exclusive_empty',lambda e:e['reason']=='no_conflict' and e['events_count']=='0'),('different_units',lambda e:e['different_units']>0),('null_unit',lambda e:e['null_units']>0),('same_cpu',lambda e:e['reason']=='same_cpu'),('candidate_wildcard',lambda e:e['reason']=='candidate_wildcard'),('query_wildcard',lambda e:e['reason']=='query_wildcard'),('other_negative_cpu',lambda e:int(e['cpu'])<-1 and e['same_units']>0),('witness_first',lambda e:e['witness']==0),('witness_middle',lambda e:0<e['witness']<int(e['events_count'])-1),('witness_last',lambda e:e['witness']>0 and e['witness']==int(e['events_count'])-1),('self_candidate',lambda e:int(e['self_at'])>=0),('257_events',lambda e:e['events_count']=='257'),('repeat_query_cpu',lambda e:e['same_units']>1)]:
  subset=[e for e in edges if predicate(e)];assert subset,category
  coverage.append(dict(category=category,cases=len(subset),reads=sum(e['reads'] for e in subset),backedges=sum(e['backedges'] for e in subset),installable=sum(e['result'] for e in subset),raw=str(raw)))
 layout=read('source-layout-reduction.log');assert all(f'layout,{name},{size}' in layout for name,size in [('perf_event',1304),('perf_event_context',240),('pmu',320)])
 sel=json.loads(read('selection.json'));assert not sel['previous_measured_readmes']
 priority=[dict(function='exclusive_event_installable',wk_run=sel['wk_run'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],original_admitted=int(sel['per_function']['admitted']),original_admission_gain=0,new_operations=0)]
 for name,data in [('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('priority.csv',priority),('native.csv',native),('cases.csv',cases)]:write(name,data)
 print(json.dumps(dict(original_native_calls=len(native),compiled_comparisons=len(cases),reads=sum(m['reads'] for m in measured),backedges=total,errors=0,measured=measured)))
if __name__=='__main__':main()
