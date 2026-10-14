#!/usr/bin/env python3
"""Audit source flag updates, exact retry state and unchanged verifier checks."""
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
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==864 and len(cases)==1728
 rows=[];attempts=[];edges=atomics=actor_writes=changed=0
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('ptrace_errors','model_errors','trace_errors','access_errors','errors')) and n['result']==n['expected']
  values=list(map(int,line.split()));ident,result,count=values[:3];assert ident==int(n['id']) and result==int(n['result']) and count==int(n['events']) and len(values)==3+3*count
  initial,failures,style,node=map(lambda k:int(n[k]),('initial','failures','style','node'));off=node;old=initial;expected=[[off,9,old]];backedges=0
  for stage in range(failures+1):
   current=old
   if stage<failures:
    if style==0:current=(old&0xfffffffc)|((stage+1)&3)
    elif style==1:current=(0xfffffffc if stage&1 else 0x7ffffffc)|((stage+2)&3)
    else:current=old^2
    if current==old:current^=4
    assert current!=old;expected.append([off,1288,current])
   owned=(old>>1)&1;desired=(old&0xfffffffc)+2+owned
   assert desired>>2==old>>2 and desired&3==(3 if owned else 2)
   expected += [[off,2056,old],[off,4104,desired],[off,8200,current]]
   attempts.append(dict(id=ident,attempt=stage,source_site=int(stage>0),expected=old,desired=desired,observed=current,owned=owned,success=int(stage==failures),upper_bits_preserved=1))
   if stage==failures:
    assert current==old;expected.append([off,264,desired]);final=desired;wanted=0 if owned else 0xffffffff;break
   old=current
   if stage>0:expected.append([1,0,0]);backedges+=1
  actual=[values[i:i+3] for i in range(3,len(values),3)]
  assert expected==actual and result==wanted and int(n['attempts'])==int(n['observed_attempts'])==failures+1
  assert int(n['backedges'])==backedges==max(failures-1,0) and int(n['winning_owned'])==owned
  diff=int(owned!=((initial>>1)&1));assert diff==int(n['result_changed'])
  edges+=backedges;atomics+=failures+1;actor_writes+=failures;changed+=diff
  rows.append(dict(id=ident,initial_raw=initial,forced_failures=failures,style=style,lock_offset=node,result_raw_i32=result,winning_old=old,winning_owned=owned,result_differs_from_initial_owned=diff,final_raw=final,original_atomic_attempts=failures+1,original_instruction_steps=n['steps'],source_reads=1,source_writes=1,actor_writes=failures,backedges=backedges,events=count,neighbor_bytes_unchanged=1,errors=0))
 error_cols=('trace_errors','prefix_errors','final_errors','model_errors','result_errors','access_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors')
 for c in cases:
  assert all(c[k]=='0' for k in error_cols) and all(c[f'phase{i}']=='0' for i in range(2,65))
  r=rows[int(c['id'])];assert int(c['events'])==r['events']
  assert int(c['pending'])==int(c['phase1'])==r['backedges']//int(c['quantum'])
 assert table('compiled/verdict.csv')==[dict(cases='1728',admitted='2',errors='0')]
 measurements=[]
 for a in table('compiled/admission.csv'):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maxstates,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert a['rc']=='0' and all(f"('{f}') is safe for any args" in log for f in ['acpi_acquire_step','probe_cas','atomic_word','stage_word'])
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert a['rc']=='-22';rejection=next(l.strip() for l in log.splitlines() if 'infinite loop detected' in l)
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0))
  if q:assert (slots,size,spills)==(13,104,7)
  assert 'actual_inlined_calls,0' in lines and 'checked_private_cas_sites,2' in lines and 'scalarized_aggregate_phis,0' in lines;selected=[c for c in cases if int(c['quantum'])==q]
  measurements.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=size,spills=spills,cuts=cuts,remaining_loops=remaining,processed=work,limit=limit,max_states_per_insn=maxstates,total_states=total,peak_states=peak,independently_verified_step=int(q>0),independently_verified_atomic_accessor=int(q>0),independently_verified_group=int(q==16),cases=len(selected),source_reads=len(rows) if q else 0,source_writes=len(rows) if q else 0,atomic_attempts=atomics if q else 0,actor_writes=actor_writes if q else 0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));b=selection['blocker'];assert b['callee']=='__acpi_acquire_global_lock' and b['functions']==841 and not selection['previous_measured_readmes'] and b['cause'].startswith('loop_bound:')
 assert 'P_X86_LOWER changed=2 unmapped=0' in read('existing-machine-lowering.log')
 ir=read('1.ll');start=ir.index('define i64 @acpi_acquire_step(');body=ir[start:ir.index('\n}',start)];fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 pre=read('shape-1.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  return 'reload word '+str(fields[reload[1]]) if reload else value
 stores={i:set() for i in range(13)}
 for value,field in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 assert stores[4]=={'1','2'}
 write('saved-state.csv',[dict(word=i,byte_offset=8*i,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+source_defs.get(v,definitions.get(v,'')) for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(13)])
 write('source-values.csv',[dict(value=name,expression=expr,raw=str(raw)) for name,expr in source_defs.items()])
 original=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];native_edges=[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')];assert original==native_edges==[['1','__acpi_acquire_global_lock.bb.1','__acpi_acquire_global_lock.bb.1']]
 block=body.split('__acpi_acquire_global_lock.bb.1:',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',block)]
 write('boundaries.csv',[dict(phase=1,latch='__acpi_acquire_global_lock.bb.1',cut_edge='source.edge.1',header='__acpi_acquire_global_lock.bb.1',header_loaded_words=';'.join(map(str,loaded)),native_edges=edges,single_step_pending=edges,resumption='retain failed retry exchange observed i32; recompute flags and next desired from it; leave peeled first exchange outside cut; result uses winning expected owned bit, not latest memory or initial sample',raw=str(raw))])
 for leaf in ['1.o','native.o']:
  target=raw/(leaf+'.inspect');target.write_bytes(gzip.decompress((raw/(leaf+'.gz')).read_bytes()))
  try:
   args=['llvm-objdump-18','--disassemble',*(['--mcpu=v3'] if leaf=='1.o' else []),str(target)];out=subprocess.check_output(args);(raw/(leaf+'-disassembly.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=0)).encode()+b'\n'+out));assert b'cmpxchg' in out
   if leaf=='1.o':assert b'cmpxchg32_32' in out
   else:assert all(f'acpi_acquire_cas_site_{i}'.encode() in out for i in [0,1])
  finally:target.unlink()
 write('priority.csv',[dict(function=b['callee'],wk_run=selection['wk_run'],busybox_paths=b['functions'],cause=b['cause'],original_admission_gain=0,new_operations=0)])
 write('native.csv',rows);write('atomic-attempts.csv',attempts);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]);write('measurements.csv',measurements)
 coverage=[]
 for label,pred in [('unowned_acquired',lambda r:r['winning_owned']==0),('owned_pending',lambda r:r['winning_owned']==1),('initial_pending_bit_cleared_on_acquire',lambda r:r['initial_raw']&3==1 and r['forced_failures']==0),('upper_bits_nonzero',lambda r:r['winning_old']>>2),('bit31_preserved',lambda r:r['winning_old']&0x80000000),('all_ones_initial',lambda r:r['initial_raw']==0xffffffff),('result_changed_from_initial',lambda r:r['result_differs_from_initial_owned']),('first_attempt_success',lambda r:r['forced_failures']==0),('first_retry_success_without_cut',lambda r:r['forced_failures']==1),('cut_resumed',lambda r:r['backedges']),('group_can_return_pending',lambda r:r['backedges']>=16),('four_not_eight_byte_alignment',lambda r:r['lock_offset']==4)]:
  subset=[r for r in rows if pred(r)];assert subset;coverage.append(dict(category=label,original_calls=len(subset),compiled_comparisons=2*len(subset),original_atomic_attempts=sum(r['original_atomic_attempts'] for r in subset),errors=0))
 write('coverage.csv',coverage)
 write('attempts.csv',[dict(stage='preflight',raw='results/proto-acpi-lock-20261014-preflight/',outcome='One actual body, two existing 32-bit locked exchange sites: peeled first attempt and retry self-edge; no guest or new operation'),dict(stage='first KVM pair',raw=str(raw),outcome='864 original/observed and 1728 BPF comparisons match all ordered atomic effects, source reads, winning flags and pending/final bytes; unchanged stock checks')])
 print(json.dumps(dict(original_calls=len(rows),compiled_comparisons=len(cases),source_reads=2*len(rows),source_writes=2*len(rows),atomic_attempts=atomics*2,actor_writes=actor_writes*2,source_backedges=edges,result_differs_from_initial_owned=changed,errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()
