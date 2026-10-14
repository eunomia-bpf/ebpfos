#!/usr/bin/env python3
"""Audit ordered reference-acquisition effects, original machine sites and stock checks."""
import argparse,csv,gzip,io,json,re,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,rows):
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==504 and len(cases)==1008
 rows=[];attempts=[];edges=atomics=source_writes=actor_writes=saturations=changed=0
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('ptrace_errors','model_errors','trace_errors','access_errors','errors')) and n['result']==n['expected']
  values=list(map(int,line.split()));ident,result,count=values[:3];assert ident==int(n['id']) and result==int(n['result']) and count==int(n['events']) and len(values)==3+3*count
  initial,failures,style,node,null=map(lambda k:int(n[k]),('initial','failures','style','node','null'));off=node+56;old=initial;expected=[] if null else [[off,9,old]];written=external=backedges=tries=saturates=0;final=old;wanted=0
  if not null and old:
   for stage in range(failures+1):
    current=old;tries+=1
    if stage<failures:
     current=old^0x80000100 if style==2 else (stage+1)*37+11
     if style==1 and stage+1==failures:current=0
     if current==old:current^=512
     assert current!=old;expected.append([off,1288,current]);external+=1
    desired=(old+1)&0xffffffff;expected += [[off,2056,old],[off,4104,desired],[off,8200,current]]
    attempts.append(dict(id=ident,attempt=stage,expected=old,desired=desired,observed=current,success=int(stage==failures),observed_zero=int(current==0)))
    if stage==failures:
     assert current==old;expected.append([off,264,desired]);written+=1;final=desired;wanted=0x100000000+node;saturates=int(bool((old|desired)&0x80000000))
     if saturates:expected.append([off,264,0xc0000000]);written+=1;final=0xc0000000
     break
    old=current;final=old
    if not old:break
    expected.append([1,0,0]);backedges+=1
  actual=[values[i:i+3] for i in range(3,len(values),3)];assert expected==actual and result==wanted and int(n['attempts'])==int(n['observed_attempts'])==tries
  assert int(n['backedges'])==backedges and int(n['saturates'])==saturates
  edges+=backedges;atomics+=tries;source_writes+=written;actor_writes+=external;saturations+=saturates;diff=int(not null and bool(result)!=bool(initial));changed+=diff
  rows.append(dict(id=ident,initial_raw=initial,forced_failures=failures,style=style,kobject_offset=node,null_argument=null,result=result,result_differs_from_initial_nonzero=diff,winning_or_zero_old=old,final_raw=final,original_atomic_attempts=tries,original_instruction_steps=n['steps'],saturating_store=saturates,source_reads=int(not null),source_writes=written,actor_writes=external,backedges=backedges,observed_zero_after_failure=int(not null and initial!=0 and not result),events=count,neighbor_bytes_unchanged=1,errors=0))
 error_cols=('trace_errors','prefix_errors','final_errors','model_errors','result_errors','access_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors')
 for c in cases:
  assert all(c[k]=='0' for k in error_cols) and all(c[f'phase{i}']=='0' for i in range(2,65))
  r=rows[int(c['id'])];assert int(c['events'])==r['events']
  assert int(c['pending'])==int(c['phase1'])==r['backedges']//int(c['quantum'])
 assert table('compiled/verdict.csv')==[dict(cases='1008',admitted='2',errors='0')]
 measurements=[]
 for a in table('compiled/admission.csv'):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maxstates,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert a['rc']=='0' and all(f"('{f}') is safe for any args" in log for f in ['kobject_get_step','probe_cas','atomic_word','stage_word'])
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:assert a['rc']=='-22';rejection=next(l.strip() for l in log.splitlines() if 'infinite loop detected' in l)
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0))
  if q:assert (slots,size,spills)==(15,120,9)
  assert 'actual_inlined_calls,0' in lines and 'checked_private_cas_sites,1' in lines and 'scalarized_aggregate_phis,0' in lines;selected=[c for c in cases if int(c['quantum'])==q]
  measurements.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=size,spills=spills,cuts=cuts,remaining_loops=remaining,processed=work,limit=limit,max_states_per_insn=maxstates,total_states=total,peak_states=peak,independently_verified_step=int(q>0),independently_verified_atomic_accessor=int(q>0),independently_verified_group=int(q==16),cases=len(selected),source_reads=sum(r['source_reads'] for r in rows) if q else 0,source_writes=source_writes if q else 0,atomic_attempts=atomics if q else 0,actor_writes=actor_writes if q else 0,saturating_stores=saturations if q else 0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));b=selection['blocker'];assert b['callee']=='kobject_get_unless_zero' and b['functions']==842 and not selection['previous_measured_readmes'] and b['cause'].startswith('loop_bound:')
 assert 'P_X86_LOWER changed=1 unmapped=0' in read('existing-machine-lowering.log')
 ir=read('1.ll');start=ir.index('define i64 @kobject_get_step(');body=ir[start:ir.index('\n}',start)];fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 pre=read('shape-1.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  return 'reload word '+str(fields[reload[1]]) if reload else value
 stores={i:set() for i in range(15)}
 for value,field in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 assert stores[4]=={'1','2'} and stores[11]=={'reload word 8','reload word 9'} and stores[12]=={'0','reload word 11'} and stores[13]=={'0','reload word 10'} and stores[14]=={'reload word 12'}
 write('saved-state.csv',[dict(word=i,byte_offset=8*i,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+source_defs.get(v,definitions.get(v,'')) for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(15)])
 write('source-values.csv',[dict(value=name,expression=expr,raw=str(raw)) for name,expr in source_defs.items()])
 original=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];native_edges=[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')];assert original==native_edges==[['1','kobject_get_unless_zero.bb.3','kobject_get_unless_zero.bb.2']]
 block=body.split('kobject_get_unless_zero.bb.2:',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',block)]
 write('boundaries.csv',[dict(phase=1,latch='kobject_get_unless_zero.bb.3',cut_edge='source.edge.1',header='kobject_get_unless_zero.bb.2',header_loaded_words=';'.join(map(str,loaded)),native_edges=edges,single_step_pending=edges,resumption='use latest nonzero 32-bit failed-CAS count as expected; retain object and count address; do not repeat entry read; observed zero completes without another exchange; saturate from winning old and incremented count',raw=str(raw))])
 for leaf in ['1.o','native.o']:
  target=raw/(leaf+'.inspect');target.write_bytes(gzip.decompress((raw/(leaf+'.gz')).read_bytes()))
  try:
   args=['llvm-objdump-18','--disassemble',*(['--mcpu=v3'] if leaf=='1.o' else []),str(target)];out=subprocess.check_output(args);(raw/(leaf+'-disassembly.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=0)).encode()+b'\n'+out));assert b'cmpxchg' in out
   if leaf=='1.o':assert b'cmpxchg32_32' in out
   else:assert b'kobject_get_cas_site_0' in out
  finally:target.unlink()
 write('priority.csv',[dict(function=b['callee'],wk_run=selection['wk_run'],busybox_paths=b['functions'],cause=b['cause'],original_admission_gain=0,new_operations=0)])
 write('native.csv',rows);write('atomic-attempts.csv',attempts);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]);write('measurements.csv',measurements)
 coverage=[]
 for label,pred in [('null_argument',lambda r:r['null_argument']),('initial_zero',lambda r:not r['null_argument'] and not r['initial_raw']),('successful_increment',lambda r:r['result']),('observed_zero_no_source_write',lambda r:r['observed_zero_after_failure']),('saturating_store',lambda r:r['saturating_store']),('initial_signed_negative',lambda r:r['initial_raw']&0x80000000),('initial_increment_overflow',lambda r:r['initial_raw']==0x7fffffff),('all_ones_initial',lambda r:r['initial_raw']==0xffffffff),('cut_resumed',lambda r:r['backedges']),('group_can_return_pending',lambda r:r['backedges']>=16)]:
  subset=[r for r in rows if pred(r)];assert subset;coverage.append(dict(category=label,original_calls=len(subset),compiled_comparisons=2*len(subset),original_atomic_attempts=sum(r['original_atomic_attempts'] for r in subset),errors=0))
 write('coverage.csv',coverage)
 write('attempts.csv',[dict(stage='priority preflight',raw='results/proto-perf-period-20261014-preflight/',outcome='perf_swevent_set_period has 841 overlapping paths; existing local CMPXCHG64 descriptor absent from extracted module; existing MC leaves the boundary unresolved; no KVM or new KOperation'),dict(stage='kobject preflight',raw='results/proto-kobject-get-20261014-preflight/',outcome='One actual body; count at byte 56; saturation helper already inlined to a volatile four-byte store, no warning import remains; no KVM'),dict(stage='first KVM pair',raw=str(raw),outcome='504 original/observed and 1008 BPF comparisons match every staged effect, return and pending/final byte; all source branches covered; unchanged stock checks'),dict(stage='report repair',raw=str(raw),outcome='Default LLVM 18 disassembly prints the v3 32-bit atomic as unknown; --mcpu=v3 restores its mnemonic on unchanged bytes; original failed assertion retained; no guest or compiler change')])
 print(json.dumps(dict(original_calls=504,compiled_comparisons=1008,source_reads=2*sum(r['source_reads'] for r in rows),source_writes=source_writes*2,atomic_attempts=atomics*2,actor_writes=actor_writes*2,saturating_stores=saturations*2,source_backedges=edges,result_differs_from_initial_nonzero=changed,errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()
