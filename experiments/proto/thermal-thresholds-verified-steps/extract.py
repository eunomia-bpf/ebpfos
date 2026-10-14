#!/usr/bin/env python3
"""Audit SHA results, memory-event replay, schedule persistence and stock checks."""
import argparse,csv,gzip,io,json,re,hashlib,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def table(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(n,rows):
  with (HERE/n).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/n).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ['native','compiled'])
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==1624 and len(cases)==3248
 rows=[];phases=[0,0];total_reads=total_writes=total_events=0
 for n,line in zip(native,read('native/oracle.txt').splitlines(),strict=True):
  assert all(n[k]=='0' for k in ['model_errors','trace_errors','access_errors','errors','result'])
  ident,count,temperature,profile,alias,reverse=[int(n[k]) for k in ['id','n','temperature','profile','alias','reverse']]
  image=bytearray(b'\xa5'*8192);BASE=0x100000000;head=BASE+976
  def node(i):return 4096+(count-1-i if reverse else i)*32
  lowoff=696 if alias==3 else node(0)+16 if alias==4 else 2048
  highoff=2048 if alias==1 else 696 if alias==2 else node(count-1)+16 if alias==4 else 2052
  def put(off,value,width):image[off:off+width]=(value&((1<<(8*width))-1)).to_bytes(width,'little')
  def val(off,width):return int.from_bytes(image[off:off+width],'little')
  def signed(v):return v-(1<<32) if v&(1<<31) else v
  put(696,temperature,4);put(976,BASE+(node(0) if count else 976),8);put(984,BASE+(node(count-1) if count else 976),8)
  for i in range(count):
   off=node(i);put(off,BASE+(node(i+1) if i+1<count else 976),8);put(off+8,BASE+(node(i-1) if i else 976),8);put(off+16,(2*i+1-count)*750,4);direction=131 if profile==0 else (1 if i&1 else 2) if profile==1 else 256+(i%4) if profile==2 else 128;put(off+20,direction,4)
  lo=[-2147483648,-500,50000,0][profile];hi=[2147483647,500,-50000,0][profile]
  if alias not in [3,4]:put(lowoff,lo,4)
  if alias not in [2,4]:put(highoff,hi,4)
  initial=bytes(image);expected=[];reads=writes=changed_reads=high_writes=low_writes=changed_visits=0
  def rd(off,width,pointer=0):
   nonlocal reads,changed_reads
   value=val(off,width);expected.append([off,(width<<1)|(pointer<<9),value]);reads+=1
   if width==4 and off>=4096 and (off-4096)%32==16 and image[off:off+4]!=initial[off:off+4]:changed_reads+=1
   return value
  def wr(off,value):
   nonlocal writes
   value&=0xffffffff;put(off,value,4);expected.append([off,264,value]);writes+=1
  sampled=signed(rd(696,4));cur=rd(976,8,1)
  while cur!=head:
   off=cur-BASE;changed_visits+=image[off+16:off+20]!=initial[off+16:off+20];t=signed(rd(off+16,4))
   if t>sampled:
    direction=rd(off+20,4)
    if direction&1:
     bound=signed(rd(highoff,4))
     if bound>t:wr(highoff,t);high_writes+=1
   cur=rd(off,8,1)
   if cur!=head:expected.append([1,0,0])
  cur=rd(984,8,1)
  while cur!=head:
   off=cur-BASE;changed_visits+=image[off+16:off+20]!=initial[off+16:off+20];t=signed(rd(off+16,4))
   if t<sampled:
    direction=rd(off+20,4)
    if direction&2:
     bound=signed(rd(lowoff,4))
     if bound<t:wr(lowoff,t);low_writes+=1
   cur=rd(off+8,8,1)
   if cur!=head:expected.append([2,0,0])
  values=list(map(int,line.split()));oid,result,events=values[:3];assert oid==ident and result==0 and len(values)==3+3*events and events==int(n['events'])
  actual=[values[i:i+3] for i in range(3,len(values),3)];assert actual==expected
  final_low=signed(val(lowoff,4));final_high=signed(val(highoff,4));assert final_low==int(n['low']) and final_high==int(n['high'])
  each=max(count-1,0);seen=[sum(e[1]==0 and e[0]==phase for e in expected) for phase in [1,2]];assert seen==[each,each] and sum(seen)==int(n['backedges'])
  phases=[a+b for a,b in zip(phases,seen,strict=True)];total_reads+=reads;total_writes+=writes;total_events+=events
  rows.append(dict(id=ident,entries=count,temperature=temperature,profile=profile,alias=alias,reverse_storage=reverse,low_offset=lowoff,high_offset=highoff,final_low=final_low,final_high=final_high,source_reads=reads,source_writes=writes,high_writes=high_writes,low_writes=low_writes,changed_threshold_reads=changed_reads,changed_entry_visits=changed_visits,backedges=sum(seen),events=events,errors=0))
 error_cols=['trace_errors','prefix_errors','final_errors','model_errors','result_errors','access_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors']
 for c in cases:
  assert all(c[k]=='0' for k in error_cols) and all(c[f'phase{i}']=='0' for i in range(3,65));r=rows[int(c['id'])];q=int(c['quantum']);assert int(c['events'])==r['events'] and int(c['pending'])==r['backedges']//q
  if q==1:assert [int(c[f'phase{i}']) for i in range(1,3)]==[max(r['entries']-1,0)]*2
 assert table('compiled/verdict.csv')==[dict(cases='3248',admitted='2',errors='0')]
 measures=[]
 for a in table('compiled/admission.csv'):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,ms,ts,ps=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert a['rc']=='0' and all(f"('{f}') is safe for any args" in log for f in ['thermal_thresholds_step','probe_read','probe_write'])
   if q==16:assert "('parser_group_16') is safe for any args" in log
   reject=''
  else:assert int(a['rc'])<0;reject=next(l.strip() for l in log.splitlines() if 'too complex' in l or 'too large' in l or 'infinite loop detected' in l)
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==2 and (remaining,cuts)==((0,2) if q else (2,0))
  if q:assert (slots,size,spills)==(21,168,15)
  assert 'actual_inlined_calls,0' in lines;selected=[c for c in cases if int(c['quantum'])==q]
  measures.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=size,spills=spills,cuts=cuts,remaining_loops=remaining,processed=work,limit=limit,max_states_per_insn=ms,total_states=ts,peak_states=ps,cases=len(selected),source_reads=total_reads if q else 0,source_writes=total_writes if q else 0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=reject,raw=str(raw)))
 selection=json.loads(read('selection.json'));b=selection['blocker'];assert b['callee']=='thermal_thresholds_handle' and b['functions']==841 and not selection['previous_measured_readmes'] and b['cause'].startswith('loop_bound:')
 ir=read('1.ll');start=ir.index('define i64 @thermal_thresholds_step(');body=ir[start:ir.index('\n}',start)];fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 pre=read('shape-1.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
 def origin(v):
  if not v.startswith('%'):return v
  expr=definitions[v];conv=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conv:return origin(conv[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  return 'reload word '+str(fields[reload[1]]) if reload else v
 stores={i:set() for i in range(21)}
 for value,field in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 assert stores[4]=={'1','2','3'} and stores[17]=={'reload word 11','reload word 14'} and stores[18]=={'reload word 12','reload word 16'} and stores[20]=={'reload word 18'}
 write('saved-state.csv',[dict(word=i,byte_offset=i*8,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+source_defs.get(v,definitions.get(v,'')) for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(21)])
 write('source-values.csv',[dict(value=v,expression=e,raw=str(raw)) for v,e in source_defs.items()])
 original=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];native_edges=[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')];assert original==native_edges
 boundaries=[]
 for phase,latch,header in original:
  blockbody=body.split(header+':',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',blockbody)];cutbody=body.split('source.edge.'+phase+':',1)[1].split('\n\n',1)[0];assignments=[str(fields[f])+' <- '+origin(v) for v,f in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',cutbody)]
  boundaries.append(dict(phase=phase,latch=latch,header=header,cut_edge='source.edge.'+phase,header_loaded_words=';'.join(map(str,loaded)),cut_assignments=';'.join(assignments),native_edges=phases[int(phase)-1],single_step_pending=phases[int(phase)-1],raw=str(raw)))
 write('boundaries.csv',boundaries);write('priority.csv',[dict(function=b['callee'],wk_run=selection['wk_run'],busybox_paths=b['functions'],cause=b['cause'],original_admission_gain=0,new_operations=0)])
 write('native.csv',rows);write('cases.csv',[{k:c[k] for k in ['quantum','id','events','calls','pending','phase1','phase2']}|dict(errors=0) for c in cases]);write('measurements.csv',measures)
 write('coverage.csv',[dict(category=label,original_calls=len(subset),compiled_comparisons=2*len(subset),source_writes=sum(r['source_writes'] for r in subset),changed_threshold_reads=sum(r['changed_threshold_reads'] for r in subset),errors=0) for label,pred in [('empty_list',lambda r:r['entries']==0),('single_entry',lambda r:r['entries']==1),('long_list',lambda r:r['entries']==65),('shared_bound_cell',lambda r:r['alias']==1),('high_aliases_temperature',lambda r:r['alias']==2),('low_aliases_temperature',lambda r:r['alias']==3),('outputs_alias_entry_temperatures',lambda r:r['alias']==4),('read_after_aliased_entry_write',lambda r:r['changed_threshold_reads']),('reverse_physical_storage',lambda r:r['reverse_storage']),('signed_temperature_extremes',lambda r:r['temperature'] in [-2147483648,2147483647]),('no_direction_bits',lambda r:r['profile']==3)] if (subset:=[r for r in rows if pred(r)])])
 write('attempts.csv',[dict(stage='preflight',raw='results/proto-thermal-thresholds-20261014-preflight/',outcome='One configured source body; two boundary loops; notifications compiled out; zone head 976 and temperature 696; no KVM'),dict(stage='first KVM pair',raw=str(raw),outcome='1624 original/observed and 3248 BPF comparisons match both outputs, all reads/writes and every pending/final input byte; unchanged stock checks')])
 print(json.dumps(dict(original_calls=1624,compiled_comparisons=3248,source_reads=2*total_reads,source_writes=2*total_writes,source_backedges=sum(phases),edges_by_phase=phases,events=2*total_events,changed_threshold_reads=2*sum(r['changed_threshold_reads'] for r in rows),changed_entry_visits=2*sum(r['changed_entry_visits'] for r in rows),errors=0,measurements=measures),indent=2))
if __name__=='__main__':main()
