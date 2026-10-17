#!/usr/bin/env python3
"""Audit retained KVM comparisons and reconstruct the original table visits."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==2268 and len(cases)==4536
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced']==n['expected'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3]
  assert identity==int(n['id']) and result==int(n['result'])
  trace=[words[i:i+3] for i in range(3,len(words),3)];assert len(trace)==count==int(n['events'])
  cursor=0
  def take(off,flags=8):
   nonlocal cursor
   x=trace[cursor];cursor+=1;assert x[:2]==[off,flags],(identity,cursor,x,off);return x[2]
  assert take(64+472,528)==BASE+4096
  target=[0,250,500,750,1000,0x80000000][int(n['target'])]
  relation=int(n['relation']);rows=int(n['rows']);range_=int(n['range'])
  minimum=300 if range_==1 else 0;maximum=800 if range_==1 else 400 if range_==2 else 0xfffffffd
  best=fallback_index=best_index=0xffffffff;fallback=0
  if relation==1:best=0;fallback=0xffffffff
  i=0;tie_reads=invalid=excluded=best_updates=fallback_updates=0;exact=False
  while True:
   freq=take(4096+12*i+8)
   if freq==0xfffffffe:assert i==rows;break
   assert i<rows
   if freq==0xffffffff:invalid+=1
   elif freq<minimum or freq>maximum:excluded+=1
   elif freq==target:best_index=i;exact=True;break
   elif relation==1:
    if freq<target:
     if freq>=best:best=freq;best_index=i;best_updates+=1
    elif freq<=fallback:fallback=freq;fallback_index=i;fallback_updates+=1
   elif relation==0:
    if freq>target:
     if freq<=best:best=freq;best_index=i;best_updates+=1
    elif freq>=fallback:fallback=freq;fallback_index=i;fallback_updates+=1
   else:
    diff=(freq-target)&0xffffffff
    if diff&0x80000000:diff=(-diff)&0xffffffff
    replace=diff<best
    if diff==best:
     assert best_index<i;previous=take(4096+12*best_index+8);tie_reads+=1
     replace=freq>previous
    if replace:best=diff;best_index=i;best_updates+=1
   i+=1
  expected=best_index if best_index<=i else fallback_index if fallback_index<=i else 0
  assert cursor==count and expected==result
  edges.append(dict(id=identity,rows=rows,profile=n['profile'],target=n['target'],range=range_,relation=relation,
   backedges=i,exact_match=int(exact),sentinel_read=int(not exact),tie_reads=tie_reads,invalid_rows=invalid,
   excluded_rows=excluded,best_updates=best_updates,fallback_updates=fallback_updates,result=result,events=count,raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])]
  assert c['events']==n['events'] and c['result']==c['oracle']==n['result']
  assert int(c['calls'])==int(c['pending'])+3
  assert int(c['phase1'])==int(c['pending']) and all(c[f'phase{i}']=='0' for i in range(2,9))
  assert int(c['pending'])==e['backedges']//int(c['quantum'])
 assert table('compiled/verdict.csv')==[{'cases':'4536','admitted':'2','errors':'0'}]
 admission={int(x['quantum']):x for x in table('compiled/admission.csv')};assert set(admission)=={0,1,16}
 rows=[]
 for q,x in admission.items():
  log=read(f'compiled/{q}-verifier.log')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('frequency_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(x['rc'])<0;rejection=next(line.strip() for line in log.splitlines() if 'too complex' in line)
  lines=read(f'shape-{q}.log').splitlines()
  assert 'source_edge,cpufreq_table_index_unsorted.bb.18,cpufreq_table_index_unsorted.bb.4' in lines
  k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','))
  assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0)) and record==slots*8
  if q:assert record==360 and spills==39 and 'phase,1,cpufreq_table_index_unsorted.bb.4' in lines
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(2268 if q else 0)
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],
   record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,
   peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),
   cases=len(selected),events=sum(int(c['events']) for c in selected),pending=sum(int(c['pending']) for c in selected),
   maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));assert selection['blocker']['functions']==841 and not selection['per_function']['admitted']
 priority=[dict(function='cpufreq_table_index_unsorted',wk_run=selection['wk_run'],busybox_paths=841,
  cause=selection['blocker']['cause'],original_admitted=0,original_admission_gain=0,new_operations=0)]
 boundary=[dict(source_latch='cpufreq_table_index_unsorted.bb.18',source_header='cpufreq_table_index_unsorted.bb.4',
  condition='all nonterminal records including invalid and out-of-range rows',resumption='read frequency from advanced 12-byte table record',
  executed_backedges=sum(e['backedges'] for e in edges),required_saved_values='table base; target/min/max/relation; next pointer/index; best and fallback indices/scores; phase',
  private_saved_cells=39,record_bytes=360,raw=str(raw))]
 # Describe the actual conservative record by following emitted stores through
 # integer/pointer conversions; this reports IR without changing it.
 ir=read('1.ll');start=ir.index('define i64 @frequency_step(');body=ir[start:ir.index('\n}',start)]
 fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
 definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value]
  conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  if reload:return 'reload word '+str(fields[reload[1]])
  return value
 stores={i:set() for i in range(45)}
 for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 semantic={0:'policy argument',1:'target frequency argument',2:'minimum frequency argument',3:'maximum low32; relation high32',
  4:'phase 0 initial / 1 pending / 2 complete',5:'completed source index',6:'captured policy',7:'captured target',8:'captured minimum',
  9:'captured maximum',10:'captured relation',11:'source table base sampled once',26:'next index PHI',27:'next table pointer PHI',
  28:'fallback candidate index PHI',29:'fallback candidate score PHI',30:'best candidate index PHI',31:'best candidate score PHI'}
 saved=[dict(word=i,byte_offset=8*i,meaning=semantic.get(i,'conservative SSA or PHI temporary'),
  stored_values='; '.join(sorted(stores[i])),raw=str(raw)) for i in range(45)]
 for name,data in [('measurements.csv',rows),('boundaries.csv',boundary),('saved-state.csv',saved),('native-edges.csv',edges),
                   ('cases.csv',cases),('native.csv',native),('priority.csv',priority)]:
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original-native calls; {len(cases)} compiled comparisons; {sum(int(c["events"]) for c in cases)} ordered reads; zero errors')
 print('Native backedges',sum(e['backedges'] for e in edges),'tie reads',sum(e['tie_reads'] for e in edges))
if __name__=='__main__':main()
