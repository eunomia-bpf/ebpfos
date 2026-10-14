#!/usr/bin/env python3
"""Audit KVM results and source table visits; describe actual emitted saved state."""
import argparse,csv,gzip,io,json,re,struct,hashlib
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
  cursor=0;phases=[0]*8;newphases=[0]*13;flag_reads=ties=retry_count=0;store_count=0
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
     i+=1;phases[7]+=1;newphases[12]+=1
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
      i+=1;phases[phase]+=1;newphases[phase-1+6*retry_count]+=1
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
   prior_best_reads=ties,result=result,index=n['index'],cached_target=n['cached_target'],**{f'phase{i+1}':v for i,v in enumerate(phases)},**{f'peeled_phase{i+1}':v for i,v in enumerate(newphases)},raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])]
  assert c['events']==n['events'] and c['result']==c['oracle']==n['result']
  assert int(c['calls'])==int(c['pending'])+3
  q=int(c['quantum']);assert q in (1,2)
  expected_phases=[e[f'phase{i}'] for i in range(1,9)] if q==1 else [e[f'peeled_phase{i}'] for i in range(1,14)]
  assert [int(c[f'phase{i}']) for i in range(1,len(expected_phases)+1)]==expected_phases
  assert all(c[f'phase{i}']=='0' for i in range(len(expected_phases)+1,17))
  assert int(c['pending'])==sum(expected_phases)
  assert sum(e[f'peeled_phase{i}'] for i in range(1,14))==sum(e[f'phase{i}'] for i in range(1,9))-e['retries']
 assert table('compiled/verdict.csv')==[{'cases':'6540','admitted':'2','errors':'0'}]
 admission={int(x['quantum']):x for x in table('compiled/admission.csv')};assert set(admission)=={0,1,2}
 rows=[]
 for q,x in admission.items():
  log=read(f'compiled/{q}-verifier.log')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('resolution_step') is safe for any args" in log
   assert all("('"+name+"') is safe for any args" in log for name in ('probe_read','probe_write'))

   rejection=''
  else:
   assert int(x['rc'])<0;rejection=next(line.strip() for line in log.splitlines() if 'too complex' in line)
  lines=read(f'shape-{q}.log').splitlines()
  if q in (0,1):assert 'source_edge,__resolve_freq.bb.51,__resolve_freq.bb.5' in lines
  else:assert 'retry_bound,__resolve_freq.bb.5,__resolve_freq.bb.51,2,backedge_requires_true,next_false,peel_1' in lines and 'after_retry_peel,loops,13' in lines
  k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','))
  assert loops==(13 if q==2 else 8) and (remaining,cuts)==((0,loops) if q else (8,0)) and record==slots*8
  if q==1:assert record==1120 and spills==134 and 'phase,1,__resolve_freq.bb.5' in lines
  if q==2:
   expected_headers=[f'__resolve_freq.bb.{n}'+suffix for suffix in ('.peel','') for n in (27,20,12,7,41,33)]+['cpufreq_table_index_unsorted.bb.4.i']
   assert [l.split(',')[2] for l in lines if l.startswith('phase,')]==expected_headers
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(3270 if q else 0)
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],
   record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,
   peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=0,
   cases=len(selected),events=sum(int(c['events']) for c in selected),pending=sum(int(c['pending']) for c in selected),
   maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));assert selection['row']['function']=='__resolve_freq'
 priority=[dict(function='__resolve_freq',wk_run=selection['wk_run'],busybox_paths=selection['row']['paths_blocked'],
  cause=selection['row']['cause'],original_admitted=0,original_admission_gain=0,new_operations=0)]
 boundary=[]
 for q in (1,2):
  lines=read(f'shape-{q}.log').splitlines();phase_headers={int(parts[1]):parts[2] for line in lines if line.startswith('phase,') for parts in [line.split(',')]}
  for line in lines:
   if not line.startswith('source_edge,'):continue
   _,latch,header=line.split(',');phase=next(k for k,v in phase_headers.items() if v==header)
   boundary.append(dict(variant=q,phase=phase,source_latch=latch,source_header=header,
    resumption='retry with false; restart selected scan' if q==1 and phase==1 else 'read next frequency after saved pointer/index advance',
    required_state='captured policy/target/range/table/sorting; updated pointer/index/best; retry Boolean only in generic form; all conservative spill definitions in saved-state.csv',
    executed_backedges=sum(e[f'phase{phase}' if q==1 else f'peeled_phase{phase}'] for e in edges),record_bytes=next(r['record_bytes'] for r in rows if r['quantum']==q),raw=str(raw)))
 # Describe the actual conservative record by following emitted stores through
 # integer/pointer conversions; this reports IR without changing it.
 saved=[];definitions_out=[]
 for q in (1,2):
  ir=read(f'{q}.ll');start=ir.index('define i64 @resolution_step(');body=ir[start:ir.index('\n}',start)]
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
  count=next(r['record_bytes']//8 for r in rows if r['quantum']==q);stores={i:set() for i in range(count)}
  for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
  blocks=dict(re.findall(r'^([\w.]+):[^\n]*\n(.*?)(?=^[\w.]+:|\Z)',body,re.M|re.S))
  for edge in boundary:
   if edge['variant']!=q:continue
   edge['latch_stores']='; '.join(f'{fields[field]} <- {origin(value)}' for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',blocks[edge['source_latch']]))
   edge['header_loaded_words']='; '.join(str(fields[field]) for field in re.findall(r'load i64, ptr (%state\.slot\w*)',blocks[edge['source_header']]))
  semantic={0:'policy argument' ,1:'requested frequency',2:'minimum',3:'maximum low32; relation high32',4:'entry/resume/complete phase',5:'completed source result'}
  saved.extend(dict(variant=q,word=i,byte_offset=8*i,meaning=semantic.get(i,'source SSA/PHI spill; see defining instruction'),stored_values='; '.join(sorted(stores[i])),raw=str(raw)) for i in range(count))
  pre=read(f'shape-{q}.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0]
  for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M):definitions_out.append(dict(variant=q,value=name,instruction=expr,raw=str(raw)))
 coverage=[dict(metric=k,value=v,raw=str(raw)) for k,v in {
  'original_native_calls':len(native),'compiled_comparisons':len(cases),'errors':0,
  'native_accesses':sum(int(n['events']) for n in native),'compiled_accesses':sum(int(c['events']) for c in cases),
  'native_stores':sum(int(n['stores']) for n in native),'null_table_originals':sum(n['null_table']=='1' for n in native),
  'retry_originals':sum(bool(e['retries']) for e in edges),'retry_returns_removed':sum(e['retries'] for e in edges),
  'originals_efficiency_flag_clear':sum(n['efficiencies']=='0' for n in native),
  'originals_efficiency_flag_set':sum(n['efficiencies']=='1' for n in native),
  **{f'originals_sorting_{order}':sum(n['sorting']==str(order) and n['null_table']=='0' for n in native) for order in range(3)},
  **{f'peeled_phase_{i}_pending':sum(e[f'peeled_phase{i}'] for e in edges) for i in range(1,14)}
 }.items()]
 attempts=[]
 campaign=raw.parent
 for suffix,description in [
  ('preflight','implication query does not prove the source guard;no KVM'),
  ('preflight-02','diagnostic IR confirms Boolean guard;query remains unknown;no KVM'),
  ('preflight-03','explicit Boolean proof and peel/fold emit;before read adapters;no KVM'),
  ('01','TC program type unavailable in selected image;no compiled execution'),
  ('02','configured syscall program type;complete separate KVM pair')]:
  path=campaign/('proto-frequency-retry-20261014-'+suffix)
  if not path.exists():continue
  def oldread(name):return gzip.decompress((path/(name+'.gz')).read_bytes()).decode()
  record=dict(attempt=suffix,shape_2_rc=json.loads(oldread('shape-2.log').splitlines()[0])['rc'],
   native_rc=oldread('native/control.rc').strip() if (path/'native/control.rc.gz').exists() else '',
   compiled_rc=oldread('compiled/control.rc').strip() if (path/'compiled/control.rc.gz').exists() else '',
   native_calls=len(list(csv.DictReader(io.StringIO(oldread('native/cases.csv'))))) if (path/'native/cases.csv.gz').exists() else 0,
   compiled_comparisons=len(list(csv.DictReader(io.StringIO(oldread('compiled/cases.csv'))))) if (path/'compiled/cases.csv.gz').exists() else 0,
   outcome=description,raw=str(path))
  attempts.append(record)
 def sections(data):
  assert data[:6]==b'\x7fELF\x02\x01';off=struct.unpack_from('<Q',data,40)[0];size,count,names=struct.unpack_from('<HHH',data,58)
  headers=[struct.unpack_from('<IIQQQQIIQQ',data,off+i*size) for i in range(count)];h=headers[names];strings=data[h[4]:h[4]+h[5]]
  return {strings[h[0]:].split(b'\0')[0].decode():data[h[4]:h[4]+h[5]] for h in headers if h[1]!=8}
 controls=[];before=campaign/'proto-frequency-retry-20261014-01';after=campaign/'proto-frequency-retry-20261014-02'
 if before.exists() and after.exists():
  for q in range(3):
   old=sections(gzip.decompress((before/f'{q}.o.gz').read_bytes()));new=sections(gzip.decompress((after/f'{q}.o.gz').read_bytes()))
   for a,b in [('.text','.text'),('tc','syscall')]:
    assert old[a]==new[b];controls.append(dict(variant=q,before_section=a,after_section=b,bytes=len(old[a]),equal=1,sha256=hashlib.sha256(old[a]).hexdigest(),before_raw=str(before),after_raw=str(after)))
  old=gzip.decompress((before/'native.o.gz').read_bytes());new=gzip.decompress((after/'native.o.gz').read_bytes());assert old==new
  controls.append(dict(variant='native',before_section='whole object',after_section='whole object',bytes=len(old),equal=1,sha256=hashlib.sha256(old).hexdigest(),before_raw=str(before),after_raw=str(after)))
 for name,data in [('coverage.csv',coverage),('attempts.csv',attempts),('code-control.csv',controls),('measurements.csv',rows),('boundaries.csv',boundary),('saved-state.csv',saved),('source-values.csv',definitions_out),('native-edges.csv',edges),
                   ('cases.csv',cases),('native.csv',native),('priority.csv',priority)]:
  if not data:continue
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original-native calls; {len(cases)} compiled comparisons; {sum(int(c["events"]) for c in cases)} ordered accesses; zero errors')
 print('Native phase counts',[sum(e[f'phase{i}'] for e in edges) for i in range(1,9)],'retry histories',sum(bool(e['retries']) for e in edges))
if __name__=='__main__':main()
