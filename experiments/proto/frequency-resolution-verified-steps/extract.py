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
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==3270 and len(cases)==6540
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced']==n['expected'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3]
  assert identity==int(n['id']) and result==int(n['result'])
  trace=[words[i:i+3] for i in range(3,3+count*3,3)];assert len(trace)==count==int(n['events'])
  cursor=0;phases=[0]*8;flag_reads=ties=retry_count=0;store_count=0
  size=int(n['rows']);sorting=int(n['sorting']);profile=int(n['profile']);relation=int(n['relation']);eff=bool(int(n['efficiencies']));minimum=300 if int(n['range']) else 0;maximum=800 if int(n['range']) else 1200
  target=min(max([0,250,500,750,1500][int(n['target'])],minimum),maximum)
  frequencies=[100+100*((i*7)%11) for i in range(size)]
  if sorting:frequencies.sort(reverse=sorting==2)
  frequencies=[0xffffffff if profile==2 and i%4==1 and i+1<size else f for i,f in enumerate(frequencies)]
  flags=[0 if profile==0 else 2 if profile==1 else 2 if i&1 else 0 for i in range(size)]
  def take(off,flags_=8,value=None):
   nonlocal cursor
   x=trace[cursor];cursor+=1;assert x[:2]==[off,flags_],(identity,cursor,x,off)
   if value is not None:assert x[2]==value,(identity,cursor,x,value)
   return x[2]
  def frequency(i):return take(4096+12*i+8,value=frequencies[i] if i<size else 0xfffffffe)
  table_pointer=take(536,528,0 if int(n['null_table']) else BASE+4096)
  if not table_pointer:
   assert cursor==count==1 and result==target and int(n['stores'])==0
   assert words[3+count*3:]==[0xdeadcafe,0xdeadcafe]
  else:
   take(544,value=sorting)
   if not sorting:
    take(536,528,BASE+4096);best_index=fallback_index=0xffffffff;best=0 if relation==1 else 0xffffffff;fallback=0xffffffff if relation==1 else 0;i=0
    while True:
     f=frequency(i)
     if f==0xfffffffe:break
     if f==0xffffffff or f<minimum or f>maximum:pass
     elif f==target:best_index=i;break
     elif relation==1:
      if f<target:
       if f>=best:best=f;best_index=i
      elif f<=fallback:fallback=f;fallback_index=i
     elif relation==0:
      if f>target:
       if f<=best:best=f;best_index=i
      elif f>=fallback:fallback=f;fallback_index=i
     else:
      diff=abs(f-target);replace=diff<best
      if diff==best:replace=f>frequency(best_index);ties+=1
      if replace:best=diff;best_index=i
     i+=1;phases[7]+=1
    index=best_index if best_index<=i else fallback_index if fallback_index<=i else 0
   else:
    take(699,2,int(eff));phase={(0,1):4,(0,2):3,(1,1):2,(1,2):1,(2,1):6,(2,2):5}[relation,sorting]
    while True:
     best=-1;i=0
     while True:
      f=frequency(i)
      if f==0xfffffffe:index=best;break
      skip=f==0xffffffff
      if not skip and eff:take(4096+12*i,value=flags[i]);flag_reads+=1;skip=bool(flags[i]&2)
      if not skip:
       if relation==0 and sorting==1:
        if f>=target:index=i;break
        best=i
       elif relation==1 and sorting==2:
        if f<=target:index=i;break
        best=i
       else:
        if f==target:index=i;break
        ahead=f>target if sorting==2 else f<target
        if ahead:best=i
        else:
         index=i if best<0 else best
         if relation==2 and best>=0:
          old=frequency(best);ties+=1
          if abs(old-target)>abs(f-target):index=i
         break
      i+=1;phases[phase]+=1
     valid=False
     if index>=0:
      selected=frequency(index);valid=minimum<=selected<=maximum
     if valid or not eff:break
     eff=False;retry_count+=1;phases[0]+=1
   assert index==int(n['index']) and target==int(n['cached_target'])
   take(712,264,index);take(708,264,target);store_count=2;frequency(index)
   assert result==frequencies[index] and cursor==count and words[3+count*3:]==[index,target]
  edges.append(dict(id=identity,rows=size,sorting=sorting,profile=profile,target=n['target'],range=n['range'],relation=relation,
   efficiencies=n['efficiencies'],null_table=n['null_table'],events=count,stores=store_count,retries=retry_count,flag_reads=flag_reads,
   prior_best_reads=ties,result=result,index=n['index'],cached_target=n['cached_target'],**{f'phase{i+1}':v for i,v in enumerate(phases)},raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])]
  assert c['events']==n['events'] and c['result']==c['oracle']==n['result']
  assert int(c['calls'])==int(c['pending'])+3
  assert sum(int(c[f'phase{i}']) for i in range(1,9))==int(c['pending']) and all(c[f'phase{i}']=='0' for i in range(9,17))
  assert int(c['pending'])==sum(e[f'phase{i}'] for i in range(1,9))//int(c['quantum'])
  if c['quantum']=='1':assert all(int(c[f'phase{i}'])==e[f'phase{i}'] for i in range(1,9))
 assert table('compiled/verdict.csv')==[{'cases':'6540','admitted':'2','errors':'0'}]
 admission={int(x['quantum']):x for x in table('compiled/admission.csv')};assert set(admission)=={0,1,16}
 rows=[]
 for q,x in admission.items():
  log=read(f'compiled/{q}-verifier.log')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('resolution_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(x['rc'])<0;rejection=next(line.strip() for line in log.splitlines() if 'too complex' in line)
  lines=read(f'shape-{q}.log').splitlines()
  assert 'source_edge,__resolve_freq.bb.51,__resolve_freq.bb.5' in lines
  k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','))
  assert loops==8 and (remaining,cuts)==((0,8) if q else (8,0)) and record==slots*8
  if q:assert record==1120 and spills==134 and 'phase,1,__resolve_freq.bb.5' in lines
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(3270 if q else 0)
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],
   record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,
   peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),
   cases=len(selected),events=sum(int(c['events']) for c in selected),pending=sum(int(c['pending']) for c in selected),
   maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));assert selection['blocker']['functions']==841 and not selection['per_function']['admitted']
 priority=[dict(function='__resolve_freq',wk_run=selection['wk_run'],busybox_paths=841,
  cause=selection['blocker']['cause'],original_admitted=0,original_admission_gain=0,new_operations=0)]
 loop_names=['efficiency retry','descending H','ascending H','descending L','ascending L','descending C','ascending C','unsorted helper']
 mappings=[('51','5'),('31','27'),('26','20'),('18','12'),('11','7'),('48','41'),('40','33')]
 boundary=[]
 for phase in range(1,9):
  latch,header=mappings[phase-1] if phase<8 else ('18.i','4.i');prefix='__resolve_freq.bb.' if phase<8 else 'cpufreq_table_index_unsorted.bb.'
  boundary.append(dict(phase=phase,loop=loop_names[phase-1],source_latch=prefix+latch,source_header=prefix+header,
   resumption='dispatch chosen relation with efficiencies false; restart scan at sampled table base' if phase==1 else 'read next frequency after 12-byte pointer/32-bit index advance',
   required_state='captured policy and arguments; sampled table/sorting; clamped target; efficiencies PHI' if phase==1 else 'advanced pointer/index; best index; captured root search values; efficiencies' if phase<8 else 'advanced pointer/index; best/fallback index and score; helper captures; caller state',
   executed_backedges=sum(e[f'phase{phase}'] for e in edges),record_bytes=1120,raw=str(raw)))
 # Describe the actual conservative record by following emitted stores through
 # integer/pointer conversions; this reports IR without changing it.
 ir=read('1.ll');start=ir.index('define i64 @resolution_step(');body=ir[start:ir.index('\n}',start)]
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
 stores={i:set() for i in range(140)}
 for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 semantic={0:'policy argument',1:'target frequency argument',2:'minimum frequency argument',3:'maximum low32; relation high32',
  4:'phase 0 initial / 1-8 saved header / 9 complete',5:'completed resolved frequency',6:'captured policy',7:'captured requested target',8:'captured minimum',9:'captured maximum',10:'captured relation',11:'clamped target',12:'sampled caller table base',13:'relation with efficiency flag cleared',14:'sampled table sorting',15:'sorted-search clamped target',16:'ascending-order predicate',17:'initial efficiencies choice',18:'helper table base sampled separately',58:'unsorted next index PHI',59:'unsorted next pointer PHI',60:'unsorted fallback index PHI',61:'unsorted fallback score PHI',62:'unsorted best index PHI',63:'unsorted best score PHI',69:'retry efficiencies PHI',70:'ascending L next pointer PHI',71:'ascending L next index PHI',72:'ascending L best index PHI',74:'descending L next pointer PHI',75:'descending L next index PHI',76:'descending L best index PHI',80:'ascending H next pointer PHI',81:'ascending H next index PHI',82:'ascending H best index PHI',86:'descending H next pointer PHI',87:'descending H next index PHI',88:'descending H best index PHI',90:'ascending C next pointer PHI',91:'ascending C next index PHI',92:'ascending C best index PHI',97:'descending C next pointer PHI',98:'descending C next index PHI',99:'descending C best index PHI',107:'completed source return PHI'}
 saved=[dict(word=i,byte_offset=8*i,meaning=semantic.get(i,'conservative SSA or PHI temporary'),
  stored_values='; '.join(sorted(stores[i])),raw=str(raw)) for i in range(140)]
 for name,data in [('measurements.csv',rows),('boundaries.csv',boundary),('saved-state.csv',saved),('native-edges.csv',edges),
                   ('cases.csv',cases),('native.csv',native),('priority.csv',priority)]:
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original-native calls; {len(cases)} compiled comparisons; {sum(int(c["events"]) for c in cases)} ordered accesses; zero errors')
 print('Native phase counts',[sum(e[f'phase{i}'] for e in edges) for i in range(1,9)],'retry histories',sum(bool(e['retries']) for e in edges))
if __name__=='__main__':main()
