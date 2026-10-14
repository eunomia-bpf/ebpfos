#!/usr/bin/env python3
"""Audit ordered version-query effects, original machine sites and stock checks."""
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
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==360 and len(cases)==720
 rows=[];attempts=[];edges=atomics=source_writes=actor_writes=fences=changed=0
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('ptrace_errors','model_errors','trace_errors','access_errors','errors')) and n['result']==n['expected']
  values=list(map(int,line.split()));ident,result,count=values[:3];assert ident==int(n['id']) and result==int(n['result']) and count==int(n['events']) and len(values)==3+3*count
  initial,failures,style,node=map(lambda k:int(n[k]),('initial','failures','style','node'));off=node+272;old=initial;expected=[[off,17,old]];written=external=backedges=tries=0
  if old&1:
   expected.append([0,16384,0]);fences+=1
  else:
   for stage in range(failures+1):
    current=old;tries+=1
    if stage<failures:
     current=old^256 if style==2 else (stage+1)*512
     if style==1 and stage+1==failures:current|=1
     if current==old:current^=256
     assert current!=old;expected.append([off,1296,current]);external+=1
    desired=old|1;expected += [[off,2064,old],[off,4112,desired],[off,8208,current]]
    attempts.append(dict(id=ident,attempt=stage,expected=old,desired=desired,observed=current,success=int(stage==failures),observed_queried=current&1))
    if stage==failures:
     assert current==old;expected.append([off,272,desired]);written+=1;break
    old=current
    if old&1:break
    expected.append([1,0,0]);backedges+=1
  actual=[values[i:i+3] for i in range(3,len(values),3)];assert expected==actual and result==old>>1 and int(n['attempts'])==int(n['observed_attempts'])==tries
  assert int(n['backedges'])==backedges and int(n['fences'])==bool(initial&1)
  edges+=backedges;atomics+=tries;source_writes+=written;actor_writes+=external;diff=int(result!=(initial>>1));changed+=diff
  rows.append(dict(id=ident,initial_raw=initial,forced_failures=failures,style=style,inode_offset=node,result=result,result_differs_from_initial=diff,final_raw=(old|1),original_atomic_attempts=tries,original_instruction_steps=n['steps'],explicit_barriers=n['fences'],source_reads=1,source_writes=written,actor_writes=external,backedges=backedges,observed_queried_after_failure=int(not(initial&1) and not written),events=count,errors=0))
 error_cols=('trace_errors','prefix_errors','final_errors','model_errors','result_errors','access_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors')
 for c in cases:
  assert all(c[k]=='0' for k in error_cols) and all(c[f'phase{i}']=='0' for i in range(2,65))
  r=rows[int(c['id'])];assert int(c['events'])==r['events']
  assert int(c['pending'])==int(c['phase1'])==r['backedges']//int(c['quantum'])
 assert table('compiled/verdict.csv')==[dict(cases='720',admitted='2',errors='0')]
 measurements=[]
 for a in table('compiled/admission.csv'):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maxstates,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert a['rc']=='0' and all(f"('{f}') is safe for any args" in log for f in ['inode_query_step','probe_cas','atomic_word','stage_word','probe_fence'])
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:assert a['rc']=='-22';rejection=next(l.strip() for l in log.splitlines() if 'infinite loop detected' in l)
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0))
  if q:assert (slots,size,spills)==(12,96,6)
  assert 'actual_inlined_calls,0' in lines and 'checked_private_cas_sites,1' in lines and 'scalarized_aggregate_phis,0' in lines and 'private_existing_mb_bindings,1' in lines;selected=[c for c in cases if int(c['quantum'])==q]
  measurements.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=size,spills=spills,cuts=cuts,remaining_loops=remaining,processed=work,limit=limit,max_states_per_insn=maxstates,total_states=total,peak_states=peak,independently_verified_step=int(q>0),independently_verified_atomic_accessor=int(q>0),independently_verified_group=int(q==16),cases=len(selected),source_reads=len(native) if q else 0,source_writes=source_writes if q else 0,atomic_attempts=atomics if q else 0,actor_writes=actor_writes if q else 0,explicit_barriers=fences if q else 0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));b=selection['blocker'];assert b['callee']=='inode_query_iversion' and b['functions']==841 and not selection['previous_measured_readmes'] and b['cause'].startswith('loop_bound:')
 assert 'P_X86_LOWER changed=1 unmapped=1' in read('existing-machine-lowering.log')
 ir=read('1.ll');start=ir.index('define i64 @inode_query_step(');body=ir[start:ir.index('\n}',start)];fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 pre=read('shape-1.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  return 'reload word '+str(fields[reload[1]]) if reload else value
 stores={i:set() for i in range(12)}
 for value,field in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 assert stores[4]=={'1','2'} and stores[10]=={'reload word 8','reload word 9'} and stores[11]=={'reload word 8','reload word 9','reload word 10'}
 write('saved-state.csv',[dict(word=i,byte_offset=8*i,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+source_defs.get(v,definitions.get(v,'')) for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(12)])
 write('source-values.csv',[dict(value=name,expression=expr,raw=str(raw)) for name,expr in source_defs.items()])
 original=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];native_edges=[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')];assert original==native_edges==[['1','inode_query_iversion.bb.3','inode_query_iversion.bb.2']]
 block=body.split('inode_query_iversion.bb.2:',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',block)]
 write('boundaries.csv',[dict(phase=1,latch='inode_query_iversion.bb.3',cut_edge='source.edge.1',header='inode_query_iversion.bb.2',header_loaded_words=';'.join(map(str,loaded)),native_edges=edges,single_step_pending=edges,resumption='use latest failed-CAS even version as expected; OR queried bit; retain version address; do not repeat entry read or explicit barrier; failed-CAS odd version completes directly',raw=str(raw))])
 for leaf in ['1.o','native.o']:
  target=raw/(leaf+'.inspect');target.write_bytes(gzip.decompress((raw/(leaf+'.gz')).read_bytes()))
  try:
   args=['llvm-objdump-18','--disassemble',str(target)];out=subprocess.check_output(args);(raw/(leaf+'-disassembly.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=0)).encode()+b'\n'+out));assert b'cmpxchg' in out
   if leaf=='1.o':assert b'lock *(u64 *)' in out or b'atomic_fetch_add' in out
   else:assert b'inode_query_mb_site' in out
  finally:target.unlink()
 write('priority.csv',[dict(function=b['callee'],wk_run=selection['wk_run'],busybox_paths=b['functions'],cause=b['cause'],original_admission_gain=0,new_operations=0)])
 write('native.csv',rows);write('atomic-attempts.csv',attempts);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]);write('measurements.csv',measurements)
 coverage=[]
 for label,pred in [('initial_queried_explicit_barrier',lambda r:r['initial_raw']&1),('initial_unqueried',lambda r:not(r['initial_raw']&1)),('successful_exchange',lambda r:r['source_writes']),('observed_queried_no_own_write',lambda r:r['observed_queried_after_failure']),('cut_resumed',lambda r:r['backedges']),('high_bit_initial_version',lambda r:r['initial_raw']>>63),('result_differs_from_entry_sample',lambda r:r['result_differs_from_initial']),('group_can_return_pending',lambda r:r['backedges']>=16)]:
  subset=[r for r in rows if pred(r)];assert subset;coverage.append(dict(category=label,original_calls=len(subset),compiled_comparisons=2*len(subset),original_atomic_attempts=sum(r['original_atomic_attempts'] for r in subset),errors=0))
 write('coverage.csv',coverage)
 write('attempts.csv',[dict(stage='priority preflight',raw='results/proto-down-read-trylock-20261014-preflight/',outcome='Scoped down_read_trylock has 209 overlapping paths; existing MC pass leaves four preemption/current-task bindings; no KVM or new low-level operation'),dict(stage='query preflight',raw='results/proto-inode-query-20261014-preflight/',outcome='Focused source has one conditional scalar CAS retry and existing barrier boundary; inode version at byte 272; no KVM'),dict(stage='first host build',raw='results/proto-inode-query-20261014-01/',outcome='Step emits but controller has unused template accessor under -Werror; no KVM'),dict(stage='second host build',raw='results/proto-inode-query-20261014-02/',outcome='Unused accessor removed; stale second atomic-site reference fails link; no KVM'),dict(stage='first KVM pair',raw=str(raw),outcome='One CAS label and one barrier label; 360 original/observed and 720 BPF comparisons match; unchanged verifier limits')])
 print(json.dumps(dict(original_calls=360,compiled_comparisons=720,source_reads=720,source_writes=source_writes*2,atomic_attempts=atomics*2,actor_writes=actor_writes*2,explicit_barriers=fences*2,source_backedges=edges,result_differs_from_initial=changed,errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()
