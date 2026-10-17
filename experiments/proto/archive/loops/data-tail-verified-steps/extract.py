#!/usr/bin/env python3
"""Replay ring records independently and audit source effects and both cuts."""
import argparse,csv,gzip,io,json,re,subprocess,collections
from pathlib import Path
HERE=Path(__file__).resolve().parent
MASK=(1<<64)-1;IDMASK=(1<<62)-1

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,rows):
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==466 and len(cases)==932
 rows=[];all_edges=[];totals=collections.Counter()
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('ptrace_errors','model_errors','trace_errors','access_errors','errors')) and n['result']==n['expected']
  values=list(map(int,line.split()));ident,result,count=values[:3];assert ident==int(n['id']) and result==int(n['result']) and count==int(n['events']) and len(values)==3+3*count
  records,profile,mode,wrap,shortcut=map(lambda k:int(n[k]),('records','profile','mode','wrap','shortcut'));base=MASK-127 if wrap else 0;target=(base+records*16)&MASK
  if shortcut==1:target=(target+1)&MASK
  if shortcut==2:target=(base-16)&MASK
  if shortcut==3:target=(base+1040)&MASK
  if shortcut==4:target=(target-2)&MASK
  image=bytearray([165]*4096)
  def put(off,value,width=8):image[off:off+width]=(value&((1<<(8*width))-1)).to_bytes(width,'little')
  def get(off,width=8):return int.from_bytes(image[off:off+width],'little')
  for off,value,width in [(0,6,4),(8,0x100000100,8),(16,0,8),(48,10,4),(56,0x100000800,8),(64,(base+records*16)&MASK,8),(72,base,8),(192,0,8)]:put(off,value,width)
  for i in range(records):
   begin=(base+i*16)&MASK;rid=((IDMASK-3 if wrap else 60)+i)&IDMASK;off=256+(rid&63)*24;state=3 if profile==1 else 3 if profile==2 and i&1 else 2;storedid=rid;storedBegin=begin
   if i==records//2:
    if profile==3:state=0
    if profile==4:state=1
    if profile==5:storedid=(rid+64)&IDMASK
    if profile in (6,7):storedBegin=(begin+16)&MASK
    if profile==7:state=3
   put(off,storedid|(state<<62));put(off+8,storedBegin);put(off+16,begin+16);put(2048+(begin&1023),rid)
  initial=image[:];expected_atomics=[];expected_actors=[];stats=collections.Counter();tail=base;wanted=1
  def more(current):return ((target-current-1)&MASK)<1024
  if not target&1 and more(tail):
   for outer in range(64):
    put(192,0);cursor=tail;valid=True
    for inner in range(64):
     rid=get(2048+(cursor&1023));off=256+(rid&63)*24;sv=get(off);state=sv>>62 if sv&IDMASK==rid else -1;put(192,sv);stats['visits']+=1
     if state not in (2,3):valid=False;break
     begin,nxt=get(off+8),get(off+16)
     if begin!=cursor:valid=False;break
     if state==2:
      expected,desired=rid|(2<<62),rid|(3<<62);stats['descriptor_attempts']+=1
      if mode==3:put(off,desired);expected_actors.append((off,desired));stats['descriptor_actor_writes']+=1
      old=get(off);expected_atomics.append((off,expected,desired,old))
      if old==expected:put(off,desired);stats['descriptor_writes']+=1
     cursor=nxt
     if not more(cursor):break
     stats['inner_edges']+=1
    else:raise AssertionError('independent inner guard')
    if not valid:
     stats['reloads']+=1
     if mode==4:
      value=(base+(records//2+1)*16)&MASK;put(72,value);expected_actors.append((72,value));stats['reload_actor_writes']+=1
     observed=get(72)
     if observed==tail:wanted=0;break
     tail=observed
    else:
     stage=stats['tail_attempts'];stats['tail_attempts']+=1
     if mode in (1,2) and stage<(1 if mode==1 else 3):
      value=(tail+16)&MASK;put(72,value);expected_actors.append((72,value));stats['tail_actor_writes']+=1
     old=get(72);expected_atomics.append((72,tail,cursor,old))
     if old==tail:put(72,cursor);stats['tail_writes']+=1;break
     tail=old
    if not more(tail):break
    stats['outer_edges']+=1
   else:raise AssertionError('independent outer guard')
  assert result==wanted
  for key in ('tail_attempts','descriptor_attempts','reloads','descriptor_writes','tail_writes','outer_edges','inner_edges'):assert stats[key]==int(n[key]),(ident,key,stats[key],n[key])
  assert int(n['actors'])==sum(stats[k] for k in ('descriptor_actor_writes','tail_actor_writes','reload_actor_writes'))
  final=image[:];image=initial[:];events=[values[i:i+3] for i in range(3,len(values),3)];seen_atomics=[];seen_actors=[];edges=[];eventstats=collections.Counter();attempt=None
  for i,(off,flags,value) in enumerate(events):
   if not flags:assert off in (1,2);edges.append(off);continue
   width=(flags&255)>>1;assert width in (4,8) and 0<=off<=4096-width
   if flags&1024:
    assert flags==1296;seen_actors.append((off,value));put(off,value);eventstats['actor_writes']+=1
   elif flags&2048:
    assert flags==2064 and i+2<len(events);d,o=events[i+1:i+3];assert d[:2]==[off,4112] and o[:2]==[off,8208];assert get(off)==o[2];seen_atomics.append((off,value,d[2],o[2]));eventstats['atomic_attempts']+=1
   elif flags&(4096|8192):continue
   elif flags&256:
    if off==192:eventstats['scratch_writes']+=1
    else:assert seen_atomics and seen_atomics[-1][0]==off and seen_atomics[-1][1]==seen_atomics[-1][3] and seen_atomics[-1][2]==value;eventstats['source_writes']+=1
    put(off,value,width)
   else:
    assert get(off,width)==value,(ident,i,off,flags,value,get(off,width));eventstats['source_reads']+=1
    if flags&1:eventstats['volatile_reads']+=1
  assert image==final and seen_atomics==expected_atomics and seen_actors==expected_actors
  assert edges.count(1)==stats['outer_edges'] and edges.count(2)==stats['inner_edges'];all_edges.append(edges)
  assert eventstats['source_writes']==stats['descriptor_writes']+stats['tail_writes']
  totals.update(eventstats);totals['events']+=count;totals['outer_edges']+=stats['outer_edges'];totals['inner_edges']+=stats['inner_edges']
  rows.append(dict(id=ident,records=records,profile=profile,interference_mode=mode,unsigned_wrap=wrap,target_case=shortcut,result=result,final_tail=get(72),original_instruction_steps=n['steps'],**dict(stats),**dict(eventstats),events=count,errors=0))
 for r in rows:
  for key in ['visits','descriptor_attempts','descriptor_writes','tail_attempts','tail_writes','reloads','outer_edges','inner_edges','descriptor_actor_writes','tail_actor_writes','reload_actor_writes','source_reads','volatile_reads','source_writes','scratch_writes','actor_writes','atomic_attempts']:r.setdefault(key,0)
 keys=list(rows[0]);rows=[{key:r[key] for key in keys} for r in rows]
 error_cols=('trace_errors','prefix_errors','final_errors','model_errors','result_errors','access_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors')
 for c in cases:
  assert all(c[k]=='0' for k in error_cols) and all(c[f'phase{i}']=='0' for i in range(3,65))
  ident=int(c['id']);q=int(c['quantum']);edges=all_edges[ident];sampled=edges[q-1::q];assert int(c['pending'])==len(sampled) and int(c['events'])==rows[ident]['events']
  assert int(c['phase1'])==sampled.count(1) and int(c['phase2'])==sampled.count(2)
 assert table('compiled/verdict.csv')==[dict(cases='932',admitted='2',errors='0')]
 measurements=[]
 for a in table('compiled/admission.csv'):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maxstates,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert a['rc']=='0' and all(f"('{f}') is safe for any args" in log for f in ['data_tail_step','probe_cas','atomic_word','stage_word'])
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:assert a['rc']=='-22';rejection=next(l.strip() for l in log.splitlines() if 'infinite loop detected' in l)
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==2 and (remaining,cuts)==((0,2) if q else (2,0))
  if q:assert (slots,size,spills)==(45,360,39)
  assert 'actual_inlined_calls,1' in lines and 'checked_private_cas_sites,2' in lines and 'scratch_total,8' in lines
  selected=[c for c in cases if int(c['quantum'])==q]
  measurements.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=size,scratch_bytes=8,spills=spills,cuts=cuts,remaining_loops=remaining,processed=work,limit=limit,max_states_per_insn=maxstates,total_states=total,peak_states=peak,independently_verified_step=int(q>0),independently_verified_atomic_accessor=int(q>0),independently_verified_group=int(q==16),cases=len(selected),**{k:totals[k] if q else 0 for k in totals},pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));b=selection['blocker'];assert b['callee']=='data_push_tail' and b['functions']==841 and not selection['previous_measured_readmes'] and b['cause'].startswith('loop_bound:')
 assert 'P_X86_LOWER changed=5 unmapped=0' in read('existing-machine-lowering.log') and 'private_aligned_pointer_loads,4' in read('private-aligned-array-bases.log')
 ir=read('1.ll');start=ir.index('define i64 @data_tail_step(');body=ir[start:ir.index('\n}',start)];fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 pre=read('shape-1.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  return 'reload word '+str(fields[reload[1]]) if reload else value
 stores={i:set() for i in range(45)}
 for value,field in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 assert stores[4]=={'1','2','3'}
 write('saved-state.csv',[dict(word=i,byte_offset=8*i,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+source_defs.get(v,definitions.get(v,'')) for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(45)])
 write('source-values.csv',[dict(value=name,expression=expr,raw=str(raw)) for name,expr in source_defs.items()])
 original=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];native_edges=[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')];assert original==native_edges==[['1','data_push_tail.bb.13','data_push_tail.bb.3'],['2','data_push_tail.bb.9','data_push_tail.bb.4']]
 boundaries=[]
 for phase,latch,header in original:
  block=body.split(header+':',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',block)]
  boundaries.append(dict(phase=phase,latch=latch,cut_edge='source.edge.'+phase,header=header,header_loaded_words=';'.join(map(str,loaded)),native_edges=totals['outer_edges' if phase=='1' else 'inner_edges'],resumption='restart walk from refreshed tail and size bits; zero only private descriptor-state cell' if phase=='1' else 'continue from already sampled next logical position and size bits; preserve outer expected tail and completed descriptor changes',raw=str(raw)))
 write('boundaries.csv',boundaries)
 for leaf in ['1.o','native.o']:
  target=raw/(leaf+'.inspect');target.write_bytes(gzip.decompress((raw/(leaf+'.gz')).read_bytes()))
  try:
   args=['llvm-objdump-18','--disassemble',*(['--mcpu=v3'] if leaf=='1.o' else []),str(target)];out=subprocess.check_output(args);(raw/(leaf+'-disassembly.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=0)).encode()+b'\n'+out));assert b'cmpxchg' in out
   if leaf=='native.o':assert all(name.encode() in out for name in ['data_tail_cas_site_0','data_tail_cas_site_1','data_tail_reload_site'])
  finally:target.unlink()
 write('priority.csv',[dict(function=b['callee'],wk_run=selection['wk_run'],busybox_paths=b['functions'],cause=b['cause'],original_admission_gain=0,new_operations=0,private_alignment_contract=1)])
 write('native.csv',rows);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],outer_phase_pending=c['phase1'],inner_phase_pending=c['phase2'],errors=0) for c in cases]);write('measurements.csv',measurements)
 coverage=[]
 for label,pred in [('false_unchanged_tail',lambda r:r['result']==0),('partial_changes_before_false',lambda r:r['result']==0 and r['descriptor_writes']),('successful_tail_exchange',lambda r:r['tail_writes']),('failed_tail_exchange',lambda r:r['tail_attempts']>r['tail_writes']),('arrived_without_own_tail_write',lambda r:r['result']==1 and r['tail_attempts'] and not r['tail_writes']),('failed_descriptor_exchange_ignored',lambda r:r['descriptor_actor_writes']),('failed_walk_refreshed_tail',lambda r:r['reload_actor_writes']),('outer_cut_resumed',lambda r:r['outer_edges']),('inner_cut_resumed',lambda r:r['inner_edges']),('unsigned_lpos_and_id_wrap',lambda r:r['unsigned_wrap'] and r['records']>7 and not r['target_case']),('data_less_target',lambda r:r['target_case']==1),('behind_target',lambda r:r['target_case']==2),('outside_ring_window',lambda r:r['target_case']==3),('target_inside_record',lambda r:r['target_case']==4),('empty_no_work',lambda r:r['records']==0)]:
  subset=[r for r in rows if pred(r)];assert subset;coverage.append(dict(category=label,original_calls=len(subset),compiled_comparisons=2*len(subset),errors=0))
 write('coverage.csv',coverage)
 write('attempts.csv',[dict(stage='root preflight',raw='results/proto-data-tail-20261014-preflight/',outcome='Root extraction exposes actual desc_read call; second extraction retains both actual bodies'),dict(stage='unqualified assembly preflight',raw='results/proto-data-tail-20261014-preflight/',outcome='Existing MC changed4/unmapped1; descriptor-array pointer value lacks alignment fact, scalar exchange remains unresolved; no guest'),dict(stage='private aligned arrays and first KVM pair',raw=str(raw),outcome='Fixture supplies four aligned pointer-load results; existing MC changed5/unmapped0, no new operation; 466 original/observed and 932 BPF comparisons pass; production alignment recovery remains open')])
 print(json.dumps(dict(original_calls=len(rows),compiled_comparisons=len(cases),per_compiled_form=dict(totals),errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()
