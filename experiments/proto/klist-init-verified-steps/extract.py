#!/usr/bin/env python3
"""Audit iterator initialization, reference retries and delayed pointer publication."""
import argparse,csv,gzip,io,json,re,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,rows):
  with (HERE/name).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==504 and len(cases)==1008
 rows=[];attempts=[];totals=dict(reads=0,source_writes=0,actor_writes=0,atomics=0,saturations=0,pointer_stores=0,backedges=0,publications=0)
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('publication_errors','ptrace_errors','model_errors','trace_errors','access_errors','errors')) and n['result']==n['expected']=='0'
  values=list(map(int,line.split()));ident,result,count=values[:3];assert ident==int(n['id']) and result==0 and count==int(n['events']) and len(values)==3+3*count
  initial,failures,style,node,null=map(lambda k:int(n[k]),('initial','failures','style','node','null'))
  off=node+24;iterator=640+(node//128-1)*32;lst=0 if null else 0x100000000+(node//128-1)*32
  old=initial;expected=[[iterator,784,lst],[iterator+8,784,0]];written=2;external=backedges=tries=saturates=published=reads=0;final=old
  if not null:
   expected.append([off,9,old]);reads=1
   if old:
    for stage in range(failures+1):
     current=old;tries+=1
     if stage<failures:
      current=old^0x80000100 if style==2 else (stage+1)*37+11
      if style==1 and stage+1==failures:current=0
      if current==old:current^=512
      assert current!=old;expected.append([off,1288,current]);external+=1
     desired=(old+1)&0xffffffff;expected += [[off,2056,old],[off,4104,desired],[off,8200,current]]
     attempts.append(dict(id=ident,attempt=stage,iterator_offset=iterator,expected=old,desired=desired,observed=current,success=int(stage==failures),observed_zero=int(current==0),original_iterator_initialized=1,original_current_node_null=1))
     if stage==failures:
      assert current==old;expected.append([off,264,desired]);written+=1;final=desired;published=1;saturates=int(bool((old|desired)&0x80000000))
      if saturates:expected.append([off,265,0xc0000000]);written+=1;final=0xc0000000
      expected.append([iterator+8,784,0x100000000+node]);written+=1
      break
     old=current;final=old
     if not old:break
     expected.append([1,0,0]);backedges+=1
  actual=[values[i:i+3] for i in range(3,len(values),3)];assert expected==actual,(ident,expected,actual)
  assert int(n['attempts'])==int(n['observed_attempts'])==tries and int(n['backedges'])==backedges and int(n['saturates'])==saturates and int(n['published'])==published
  for k,v in dict(reads=reads,source_writes=written,actor_writes=external,atomics=tries,saturations=saturates,pointer_stores=2+published,backedges=backedges,publications=published).items():totals[k]+=v
  rows.append(dict(id=ident,initial_raw=initial,forced_failures=failures,style=style,node_offset=node,iterator_offset=iterator,list_value=lst,null_node=null,final_raw=final,current_node_published=published,original_atomic_attempts=tries,original_pre_publication_checks=tries,original_instruction_steps=n['steps'],saturating_store=saturates,source_reads=reads,source_writes=written,source_pointer_stores=2+published,actor_writes=external,backedges=backedges,observed_zero_after_failure=int(not null and initial!=0 and not published),events=count,neighbor_bytes_unchanged=1,errors=0))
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
   assert a['rc']=='0' and all(f"('{f}') is safe for any args" in log for f in ['klist_init_step','probe_cas','atomic_word','stage_word','probe_write','store64','store32'])
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:assert a['rc']=='-22';rejection=next(l.strip() for l in log.splitlines() if 'infinite loop detected' in l or 'too complex' in l or 'program is too large' in l)
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0))
  assert size==slots*8 and 'actual_inlined_calls,0' in lines and 'checked_private_cas_sites,1' in lines and 'scalarized_aggregate_phis,0' in lines;selected=[c for c in cases if int(c['quantum'])==q]
  measurements.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_words=slots,record_bytes=size,spills=spills,cuts=cuts,remaining_loops=remaining,processed=work,limit=limit,max_states_per_insn=maxstates,total_states=total,peak_states=peak,independently_verified_step=int(q>0),independently_verified_atomic_accessor=int(q>0),independently_verified_group=int(q==16),cases=len(selected),source_reads=totals['reads'] if q else 0,source_writes=totals['source_writes'] if q else 0,atomic_attempts=totals['atomics'] if q else 0,actor_writes=totals['actor_writes'] if q else 0,saturating_stores=totals['saturations'] if q else 0,pointer_stores=totals['pointer_stores'] if q else 0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));b=selection['blocker'];assert b['function']=='klist_iter_init_node' and int(b['paths_blocked'])==841 and not selection['previous_measured_readmes'] and b['cause'].startswith('verifier_limit:')
 assert selection['per_function']['failure_cause']=="pointer_provenance: # invalid mem access 'mem_or_null'"
 assert 'P_X86_LOWER changed=1 unmapped=0' in read('existing-machine-lowering.log')
 ir=read('1.ll');start=ir.index('define i64 @klist_init_step(');body=ir[start:ir.index('\n}',start)];fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 pre=read('shape-1.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  return 'reload word '+str(fields[reload[1]]) if reload else value
 words=measurements[1]['record_words'];stores={i:set() for i in range(words)}
 for value,field in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 assert words==16 and measurements[1]['spills']==10 and stores[4]=={'1','2'} and stores[5]=={'0'}
 assert stores[13]=={'reload word 11','reload word 12'} and stores[14]=={'0','reload word 13'} and stores[15]=={'reload word 14'}
 write('saved-state.csv',[dict(word=i,byte_offset=8*i,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+source_defs.get(v,definitions.get(v,'')) for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(words)])
 write('source-values.csv',[dict(value=name,expression=expr,raw=str(raw)) for name,expr in source_defs.items()])
 original=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];native_edges=[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')];assert original==native_edges==[['1','klist_iter_init_node.bb.3','klist_iter_init_node.bb.2']]
 block=body.split('klist_iter_init_node.bb.2:',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',block)]
 write('boundaries.csv',[dict(phase=1,latch='klist_iter_init_node.bb.3',cut_edge='source.edge.1',header='klist_iter_init_node.bb.2',header_loaded_words=';'.join(map(str,loaded)),native_edges=totals['backedges'],single_step_pending=totals['backedges'],resumption='reuse nonzero count returned by failed 32-bit exchange; retain node and iterator field address; do not repeat iterator initialization or initial volatile count read; publish current node only after successful acquisition and source saturation',raw=str(raw))])
 for leaf in ['1.o','native.o']:
  target=raw/(leaf+'.inspect');target.write_bytes(gzip.decompress((raw/(leaf+'.gz')).read_bytes()))
  try:
   args=['llvm-objdump-18','--disassemble',*(['--mcpu=v3'] if leaf=='1.o' else []),str(target)];out=subprocess.check_output(args);(raw/(leaf+'-disassembly.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=0)).encode()+b'\n'+out));assert b'cmpxchg' in out
   if leaf=='1.o':assert b'cmpxchg32_32' in out
   else:assert b'klist_init_cas_site_0' in out
  finally:target.unlink()
 # Check actual source and lowered access widths, including the final pointer stores.
 original_ir=read('source.ll');assert original_ir.count('store ptr ')==3 and original_ir.count('store volatile i32 ')==1 and original_ir.count('load volatile i32,')==1
 assert 'store i64 %' in ir and 'store volatile i32 ' in ir
 write('priority.csv',[dict(function=b['function'],wk_worklist=selection['wk_run'],busybox_paths=b['paths_blocked'],worklist_cause=b['cause'],latest_full_run=selection['latest_full_run'],latest_full_cause=selection['per_function']['failure_cause'],original_admission_gain=0,new_operations=0)])
 write('native.csv',rows);write('atomic-attempts.csv',attempts);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]);write('measurements.csv',measurements)
 coverage=[]
 for label,pred in [('null_node_and_list',lambda r:r['null_node']),('initial_zero_still_initializes_iterator',lambda r:not r['null_node'] and not r['initial_raw']),('acquired_node_published',lambda r:r['current_node_published']),('observed_zero_retains_null_current',lambda r:r['observed_zero_after_failure']),('saturation_before_publication',lambda r:r['saturating_store']),('initial_signed_negative',lambda r:r['initial_raw']&0x80000000),('initial_increment_overflow',lambda r:r['initial_raw']==0x7fffffff),('all_ones_initial_still_publishes',lambda r:r['initial_raw']==0xffffffff and r['current_node_published']),('cut_resumed_without_reinitialization',lambda r:r['backedges']),('group_can_return_pending',lambda r:r['backedges']>=16)]:
  subset=[r for r in rows if pred(r)];assert subset;coverage.append(dict(category=label,original_calls=len(subset),compiled_comparisons=2*len(subset),original_atomic_attempts=sum(r['original_atomic_attempts'] for r in subset),errors=0))
 write('coverage.csv',coverage)
 write('attempts.csv',[dict(stage='priority preflight',raw='results/proto-klist-init-20261014-preflight/',outcome='Actual root selected from WK BusyBox worklist verifier_limit on 841 paths; newer full run stops earlier on mem_or_null; no original admission gain'),dict(stage='first KVM pair',raw=str(raw),outcome='504 original/observed and 1008 BPF comparisons match ordered iterator initialization, atomic attempts, saturation, conditional publication and all pending/final bytes'),dict(stage='report repair',raw=str(raw),outcome='Access-width assertion expected a space after the load type; LLVM prints a comma. Repaired report only; unchanged source, objects and completed guests; initial report and failure retained')])
 print(json.dumps(dict(original_calls=504,compiled_comparisons=1008,original_totals=totals,compiled_totals={k:2*v for k,v in totals.items()},errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()
