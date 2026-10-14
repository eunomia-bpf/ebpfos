#!/usr/bin/env python3
"""Audit original traced instructions, ordered list effects and checker results."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,rows):
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==648 and len(cases)==1296
 rows=[];attempts=[];edges=atomics=source_writes=actor_writes=changed=0
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('publication_errors','ptrace_errors','model_errors','trace_errors','access_errors','errors')) and n['result']==n['expected']
  values=list(map(int,line.split()));ident,result,count=values[:3];assert ident==int(n['id']) and result==int(n['result']) and count==int(n['events']) and len(values)==3+3*count
  empty,failures,style,node,order=map(lambda k:int(n[k]),('empty','failures','style','node','order'));page=node;node+=8;old=0 if empty else BASE+3584;expected=[[page+40,272,order],[1000,529,old]];written=1;external=0
  for stage in range(failures+1):
   expected.append([node,784,old]);written+=1;current=old
   if stage<failures:
    current=0 if (style==1 and stage&1) or (style==2 and stage+1==failures and old) else BASE+3072+(stage%31)*8
    assert current!=old;expected.append([1000,1808,current]);external+=1
   expected += [[1000,2576,old],[1000,4624,BASE+node],[1000,8720,current]]
   attempts.append(dict(id=ident,attempt=stage,expected=old,desired=BASE+node,observed=current,success=int(stage==failures),original_link_and_order_checked=1))
   if stage==failures:
    assert current==old;expected.append([1000,784,BASE+node]);written+=1;wanted=0;break
   old=current
   if stage:expected.append([1,0,0])
  actual=[values[i:i+3] for i in range(3,len(values),3)];assert sum(e[0]==page+40 and e[1]==272 for e in actual)==1;assert expected==actual and result==wanted and int(n['attempts'])==int(n['observed_attempts'])==failures+1
  backedges=max(0,failures-1);assert int(n['backedges'])==backedges;edges+=backedges;atomics+=failures+1;source_writes+=written;actor_writes+=external;diff=int(old!=(0 if empty else BASE+3584));changed+=diff
  rows.append(dict(id=ident,initial_empty=empty,failed_compares=failures,style=style,page_offset=page,new_node_offset=node,order_u32=order,result=result,winning_head_differs_from_initial=diff,private_store_count=1,private_before_all_atomics=1,winning_previous=old,original_atomic_attempts=failures+1,original_instruction_steps=n['steps'],publication_errors=0,source_reads=1,source_writes=written,actor_writes=external,backedges=backedges,events=count,errors=0))
 error_cols=('trace_errors','prefix_errors','final_errors','model_errors','result_errors','access_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors')
 for c in cases:
  assert all(c[k]=='0' for k in error_cols) and all(c[f'phase{i}']=='0' for i in range(2,65))
  assert int(c['events'])==rows[int(c['id'])]['events'];assert int(c['pending'])==rows[int(c['id'])]['backedges']//int(c['quantum'])==int(c['phase1'])
 assert table('compiled/verdict.csv')==[dict(cases='1296',admitted='2',errors='0')]
 measurements=[]
 for a in table('compiled/admission.csv'):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maxstates,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert a['rc']=='0' and all(f"('{f}') is safe for any args" in log for f in ['page_zone_step','probe_cas','atomic_word','stage_word'])
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:assert a['rc']=='-22';rejection=next(l.strip() for l in log.splitlines() if 'infinite loop detected' in l)
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0))
  if q:assert (slots,size,spills)==(14,112,8)
  assert 'actual_inlined_calls,0' in lines and 'checked_private_cas_sites,2' in lines and 'scalarized_aggregate_phis,0' in lines;selected=[c for c in cases if int(c['quantum'])==q]
  measurements.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=size,spills=spills,cuts=cuts,remaining_loops=remaining,processed=work,limit=limit,max_states_per_insn=maxstates,total_states=total,peak_states=peak,independently_verified_step=int(q>0),independently_verified_atomic_accessor=int(q>0),independently_verified_group=int(q==16),cases=len(selected),source_reads=len(native) if q else 0,source_writes=source_writes if q else 0,atomic_attempts=atomics if q else 0,actor_writes=actor_writes if q else 0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));b=selection['blocker'];assert b['callee']=='add_page_to_zone_llist' and b['functions']==841 and not selection['previous_measured_readmes'] and b['cause'].startswith('loop_bound:')
 assert 'P_X86_LOWER changed=2 unmapped=0' in read('existing-machine-lowering.log')
 ir=read('1.ll');start=ir.index('define i64 @page_zone_step(');body=ir[start:ir.index('\n}',start)];fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 pre=read('shape-1.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M));assert source_defs['%capture.v8']=='trunc i64 %capture.v7 to i32';assert 'zext i32 %capture.v8 to i64' in pre
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  return 'reload word '+str(fields[reload[1]]) if reload else value
 stores={i:set() for i in range(14)}
 for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 write('saved-state.csv',[dict(word=i,byte_offset=8*i,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+source_defs.get(v,definitions.get(v,'')) for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(14)])
 write('source-values.csv',[dict(value=name,expression=expr,raw=str(raw)) for name,expr in source_defs.items()])
 original=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];native_edges=[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')];assert original==native_edges==[['1','add_page_to_zone_llist.bb.1','add_page_to_zone_llist.bb.1']]
 block=body.split('add_page_to_zone_llist.bb.1:',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',block)];assert loaded==[13,9,10,9,12] and block.count('call void @probe_write(')==1 and '@probe_read(' not in block
 write('boundaries.csv',[dict(phase=1,latch='add_page_to_zone_llist.bb.1',cut_edge='source.edge.1',header='add_page_to_zone_llist.bb.1',header_loaded_words=';'.join(map(str,loaded)),native_edges=edges,single_step_pending=edges,resumption='keep one-time zero-extended order store outside resume; retain page-link and zone-head addresses and failed-CAS observed pointer; write observed pointer to page link before retry publication',raw=str(raw))])
 # Retain actual machine evidence for the stock atomic and the two original labels.
 import subprocess
 for leaf in ['1.o','native.o']:
  target=raw/(leaf+'.inspect');target.write_bytes(gzip.decompress((raw/(leaf+'.gz')).read_bytes()))
  try:
   args=['llvm-objdump-18','--disassemble',*(['--mcpu=v3'] if leaf=='1.o' else []),str(target)];out=subprocess.check_output(args);(raw/(leaf+'-disassembly.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=0)).encode()+b'\n'+out));assert (b'cmpxchg' in out if leaf=='1.o' else all(f'page_zone_cas_site_{i}'.encode() in out for i in [0,1]) and b'lock' in out)
  finally:target.unlink()
 write('priority.csv',[dict(function=b['callee'],wk_run=selection['wk_run'],busybox_paths=b['functions'],cause=b['cause'],original_admission_gain=0,new_operations=0)])
 write('native.csv',rows);write('atomic-attempts.csv',attempts);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]);write('measurements.csv',measurements)
 coverage=[]
 for label,pred in [('initial_empty',lambda r:r['initial_empty']),('initial_nonempty',lambda r:not r['initial_empty']),('no_interference',lambda r:not r['failed_compares']),('forced_failed_compare',lambda r:r['failed_compares']),('cut_resumed',lambda r:r['backedges']),('cleared_winning_head',lambda r:r['winning_previous']==0 and r['failed_compares']),('winning_head_changed',lambda r:r['winning_head_differs_from_initial']),('group_can_return_pending',lambda r:r['failed_compares']>16),('order_bit31_zero_extended',lambda r:r['order_u32']&0x80000000),('order_all_ones_zero_extended',lambda r:r['order_u32']==0xffffffff),('prefix_preserved_across_resume_with_bit31',lambda r:r['backedges'] and r['order_u32']&0x80000000)]:
  subset=[r for r in rows if pred(r)];assert subset;coverage.append(dict(category=label,original_calls=len(subset),compiled_comparisons=2*len(subset),original_atomic_attempts=sum(r['original_atomic_attempts'] for r in subset),errors=0))
 write('coverage.csv',coverage)
 write('attempts.csv',[dict(stage='initial preflight',raw='results/proto-page-zone-20261014-preflight/',outcome='Initial host session unavailable, no extraction receipt or focused IR; no matching process, no cause assigned, no execution claim'),dict(stage='retried preflight',raw='results/proto-page-zone-20261014-preflight/',outcome='Focused original extraction completed; page next 8/private 40 and zone head 1000; one retry, two existing aligned pointer exchange sites; no guest'),dict(stage='first KVM pair',raw=str(raw),outcome='648 original/observed calls and 1296 compiled comparisons; complete ordered prefix, order width and publication checks pass with unchanged stock limits')])
 print(json.dumps(dict(original_calls=len(native),compiled_comparisons=len(cases),source_reads=2*len(native),source_writes=source_writes*2,private_stores=2*len(native),atomic_attempts=atomics*2,actor_writes=actor_writes*2,source_backedges=edges,winning_head_differs_from_initial=changed,errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()
