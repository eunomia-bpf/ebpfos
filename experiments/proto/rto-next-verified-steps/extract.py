#!/usr/bin/env python3
"""Audit source operations and both KVM forms, then extract small compiler data."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,rows):
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==4640 and len(cases)==9280
 rows=[];coverage=Counter();edges=reads=writes=volatile=0
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('model_errors','trace_errors','access_errors','errors')) and n['result']==n['expected']
  words=list(map(int,line.split()));ident,result,count=words[:3];assert ident==int(n['id']) and result==int(n['result']) and count==int(n['events']) and len(words)==3+count*3
  actual=[words[i:i+3] for i in range(3,len(words),3)];cpu,nr,mask,cursor,old,nxt=map(lambda k:int(n[k]),('cpu','nr','mask','cursor','generation','next'));cursor&=0xffffffff;generation=old;expected=[];self_skips=retries=0
  memory=bytearray(b'\xa5'*4096)
  def put(off,width,value):memory[off:off+width]=value.to_bytes(width,'little')
  for off,width,value in ((2048,4,cpu),(2056,4,nr),(160,4,cursor),(156,4,old),(164,4,nxt),(176,8,mask)):put(off,width,value)
  def rd(off,width,v=False):expected.append([off,width*2+int(v),int.from_bytes(memory[off:off+width],'little')]);return expected[-1][2]
  def wr(off,width,value):put(off,width,value);expected.append([off,width*2+256,value])
  assert rd(2048,4)==cpu
  while True:
   start=(rd(160,4)+1)&0xffffffff;selected=8
   if start<8:
    bits=rd(176,8)&255&((2**64-1)<<start)
    if bits:selected=(bits&-bits).bit_length()-1
   wr(160,4,selected)
   if selected==cpu:self_skips+=1;expected.append([1,0,0]);continue
   bound=rd(2056,4)
   if selected<bound:wanted=selected;break
   wr(160,4,0xffffffff);sample=rd(164,4,True);previous=rd(156,4)
   if sample==previous:wanted=0xffffffff;break
   wr(156,4,sample);generation=sample;retries+=1;expected.append([1,0,0])
  assert expected==actual and wanted==result and int(n['final_cursor'])==int.from_bytes(memory[160:164],'little') and int(n['final_generation'])==generation
  assert self_skips==int(n['self_skips']) and retries==int(n['retries']) and self_skips+retries==int(n['backedges'])
  r=sum(bool(f) and not f&256 for _,f,_ in actual);w=sum(bool(f&256) for _,f,_ in actual);v=sum(bool(f&1) for _,f,_ in actual);e=self_skips+retries
  reads+=r;writes+=w;volatile+=v;edges+=e
  for label,yes in [('empty_mask',not mask&255),('self_only',mask&255==1<<cpu),('selected_cpu_return',result!=0xffffffff),('exhausted_return',result==0xffffffff),('self_skip',self_skips),('generation_retry',retries),('equal_generation',old==nxt),('high_mask_bits_ignored',mask>>8),('runtime_nr_below_configuration',nr<8),('start_outside_bitmap',start>=8),('negative_generation',old>=2**31 or nxt>=2**31)]:
   if yes:coverage[label]+=1
  rows.append(dict(id=ident,cpu=cpu,nr=nr,mask=mask,initial_cursor=int(n['cursor']),initial_generation=old,next_generation=nxt,result=result,final_cursor=int(n['final_cursor']),final_generation=generation,self_skips=self_skips,generation_retries=retries,reads=r,volatile_reads=v,writes=w,backedges=e,events=count,errors=0))
 error_cols=('trace_errors','prefix_errors','final_errors','model_errors','result_errors','access_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors')
 for c in cases:
  assert all(c[k]=='0' for k in error_cols);assert all(c[f'phase{i}']=='0' for i in range(2,65))
  if c['quantum']=='1':assert int(c['pending'])==rows[int(c['id'])]['backedges']==int(c['phase1'])
 assert table('compiled/verdict.csv')==[dict(cases='9280',admitted='2',errors='0')]
 measurements=[]
 for a in table('compiled/admission.csv'):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maxstates,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  rejection=''
  if q:
   assert a['rc']=='0' and "('rto_next_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
  else:
   assert a['rc']=='-22';rejection=next(l.strip() for l in log.splitlines() if 'infinite loop detected' in l)
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0))
  if q:assert (slots,size,spills)==(19,152,13)
  selected=[c for c in cases if int(c['quantum'])==q]
  measurements.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=size,spills=spills,cuts=cuts,remaining_loops=remaining,processed=work,limit=limit,max_states_per_insn=maxstates,total_states=total,peak_states=peak,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),reads=reads if q else 0,volatile_reads=volatile if q else 0,writes=writes if q else 0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));b=selection['blocker'];assert b['callee']=='rto_next_cpu' and b['functions']==841 and not selection['previous_measured_readmes'] and b['cause'].startswith('loop_bound:')
 assert 'P_X86_LOWER changed=2 unmapped=1' in read('existing-machine-lowering.log') and 'CTTZ_LOWERING lowered=1 ctlz=0' in read('existing-count-lowering.log') and 'fixture_decoded_gs_base_zero_bindings,1' in read('fixture-gs-binding.log')
 ir=read('1.ll');start=ir.index('define i64 @rto_next_step(');body=ir[start:ir.index('\n}',start)];fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  return 'reload word '+str(fields[reload[1]]) if reload else value
 stores={i:set() for i in range(19)}
 for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 write('saved-state.csv',[dict(word=i,byte_offset=8*i,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+definitions[v] for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(19)])
 original=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];native_edges=[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')];assert original==native_edges==[['1','rto_next_cpu.bb.8','rto_next_cpu.bb.1']]
 block=body.split('rto_next_cpu.bb.1:',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',block)]
 write('boundaries.csv',[dict(phase=1,latch='rto_next_cpu.bb.8',cut_edge='source.edge.1',header='rto_next_cpu.bb.1',header_loaded_words=';'.join(map(str,loaded)),native_edges=edges,single_step_pending=edges,resumption='reload cursor field at source header; retain one-time sampled CPU and root-field addresses; prior cursor/generation writes already applied',raw=str(raw))])
 write('priority.csv',[dict(function=b['callee'],wk_run=selection['wk_run'],busybox_paths=b['functions'],cause=b['cause'],original_admission_gain=0,new_operations=0)])
 write('native.csv',rows);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]);write('coverage.csv',[dict(category=k,original_calls=v,compiled_comparisons=v*2,errors=0) for k,v in sorted(coverage.items())]);write('measurements.csv',measurements)
 write('attempts.csv',[dict(stage='preflight',raw='results/proto-rto-next-20261014-preflight/',outcome='Focused root and unused bitmap-helper extraction; source loop/layout inspection; no KVM'),dict(stage='first build',raw='results/proto-rto-next-20261014-01/',outcome='Existing pass leaves GS load unbound; obsolete helper-154 fixture expectation fails; no KVM'),dict(stage='separate KVM pair',raw=str(raw),outcome='Existing MC decoder binds original GS MOV32 to private GS-base-zero cell; 4640 original and 9280 compiled matches; unsplit rejects; one-cut forms independently admit')])
 print(json.dumps(dict(original_calls=len(native),compiled_comparisons=len(cases),reads=reads*2,volatile_reads=volatile*2,writes=writes*2,source_backedges=edges,errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()
