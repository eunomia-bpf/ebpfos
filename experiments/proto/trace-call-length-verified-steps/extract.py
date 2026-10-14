#!/usr/bin/env python3
"""Reconstruct both original scans and audit every saved continuation."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,rows):
  with (HERE/name).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==368 and len(cases)==736
 rows=[];pattern=[0x80,0xff,ord('a'),ord(':'),ord('_'),ord('x')]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('input_errors','access_errors','errors'))
  ident,a,b,selector,alias=map(lambda k:int(n[k]),('id','system_length','event_length','selector','alias'))
  result=1 if a+1+b>=32 else 32-(a+1+b)
  assert int(n['original'])==int(n['result'])==int(n['expected'])==result
  expected=[[16,528,BASE+256],[256,528,BASE+1024]]
  for i in range(a+1):
   expected.append([1024+i,2,0 if i==a else pattern[i%6]])
   if i<a:expected.append([1,0,0])
  event=1024+a-b if alias else 4096
  expected.append([88,8,selector|0x40000000])
  expected.append([24,528,BASE+(512 if selector==8 else event)])
  if selector==8:expected.append([512,528,BASE+event])
  for i in range(b+1):
   expected.append([event+i,2,0 if i==b else pattern[((a-b+i) if alias else (i+3))%6]])
   if i<b:expected.append([2,0,0])
  values=list(map(int,line.split()));rid,rresult,count=values[:3];assert (rid,rresult,count)==(ident,result,int(n['events'])) and len(values)==3+3*count
  actual=[values[i:i+3] for i in range(3,len(values),3)];assert actual==expected
  assert (int(n['phase1']),int(n['phase2']))==(a,b)
  reads=sum(bool(e[1]) for e in actual);assert reads==a+b+6+(selector==8)
  rows.append(dict(id=ident,system_length=a,event_length=b,selector=selector,overlapping_strings=alias,result=result,source_reads=reads,source_writes=0,system_backedges=a,event_backedges=b,events=count,errors=0))
 error_cols=('trace_errors','prefix_errors','final_errors','model_errors','result_errors','access_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors')
 for c in cases:
  assert all(c[k]=='0' for k in error_cols) and all(c[f'phase{i}']=='0' for i in range(3,65))
  r=rows[int(c['id'])];q=int(c['quantum']);a=r['system_length'];b=r['event_length']
  assert int(c['pending'])==(a+b)//q and int(c['phase1'])==a//q and int(c['phase2'])==(a+b)//q-a//q and int(c['events'])==r['events']
 assert table('compiled/verdict.csv')==[dict(cases='736',admitted='2',errors='0')]
 measurements=[]
 for a in table('compiled/admission.csv'):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log')
  work,limit,maxstates,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert a['rc']=='0' and "('call_length_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:assert a['rc']=='-7';rejection=next(l.strip() for l in log.splitlines() if '8193 jumps is too complex' in l)
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','))
  assert loops==2 and (remaining,cuts)==((0,2) if q else (2,0))
  if q:assert (slots,size,spills)==(21,168,15)
  assert 'actual_inlined_calls,2' in lines
  selected=[c for c in cases if int(c['quantum'])==q]
  measurements.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=size,spills=spills,cuts=cuts,remaining_loops=remaining,processed=work,limit=limit,max_states_per_insn=maxstates,total_states=total,peak_states=peak,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),source_reads=sum(r['source_reads'] for r in rows) if q else 0,source_writes=0,events=sum(r['events'] for r in rows) if q else 0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));b=selection['blocker'];assert b['callee']=='get_call_len' and b['functions']==841 and b['cause']=='blocked_subprogram: verifier_limit' and not selection['previous_measured_readmes']
 assert selection['per_function']['own_body_verdict']=='not_checked'
 ir=read('1.ll');start=ir.index('define i64 @call_length_step(');body=ir[start:ir.index('\n}',start)]
 fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
 definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 pre=read('shape-1.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  return 'reload word '+str(fields[reload[1]]) if reload else value
 stores={i:set() for i in range(21)}
 for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 assert stores[14]=={'reload word 7','reload word 8'} and stores[17]=={'reload word 19','reload word 13'}
 assert stores[18]=={'reload word 14'} and stores[20]=={'reload word 17'}
 assert 'sub i64 %strlen.exit.v0, %strlen.exit.v1' in pre and 'sub i64 %strlen.exit.v3, %strlen.exit.v4' in pre and 'trunc i64 %strlen.exit.v7 to i32' in pre and 'icmp sgt i32 %strlen.exit.v8, 31' in pre
 write('saved-state.csv',[dict(word=i,byte_offset=8*i,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+source_defs.get(v,definitions.get(v,'')) for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(21)])
 write('source-values.csv',[dict(value=name,expression=expr,raw=str(raw)) for name,expr in source_defs.items()])
 expected_edges=[['1','strlen.bb.1.i1','strlen.bb.1.i1'],['2','strlen.bb.1.i','strlen.bb.1.i']]
 for name in ['shape-1.log','native-shape.log']:
  assert [l.split(',')[1:] for l in read(name).splitlines() if l.startswith('original_edge,')]==expected_edges
 boundaries=[]
 for phase,header,_ in expected_edges:
  block=body.split(header+':',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',block)];n=int(phase)
  boundaries.append(dict(phase=n,latch=header,cut_edge='source.edge.'+phase,header=header,header_loaded_words=';'.join(map(str,loaded)),next_cursor_word=8 if n==1 else 13,resume_phi_word=14 if n==1 else 17,native_edges=sum(r['system_length' if n==1 else 'event_length'] for r in rows),resumption='read next system byte; retain original system base' if n==1 else 'read next event byte; retain original event base and completed system terminating cursor/base until final subtraction',raw=str(raw)))
 write('boundaries.csv',boundaries)
 write('priority.csv',[dict(function=b['callee'],wk_run=selection['wk_run'],busybox_paths=b['functions'],cause=b['cause'],own_body_verdict='not_checked',original_admission_gain=0,new_operations=0)])
 write('native.csv',rows);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],system_phase=c['phase1'],event_phase=c['phase2'],errors=0) for c in cases]);write('measurements.csv',measurements)
 coverage=[]
 for label,pred in [('both_empty',lambda r:r['system_length']==r['event_length']==0),('empty_system',lambda r:r['system_length']==0),('empty_event',lambda r:r['event_length']==0),('below_column32',lambda r:r['system_length']+1+r['event_length']<32),('at_column32',lambda r:r['system_length']+1+r['event_length']==32),('above_column32',lambda r:r['system_length']+1+r['event_length']>32),('event_resumes_with_completed_system',lambda r:r['event_length'] and r['system_length']),('overlapping_names',lambda r:r['overlapping_strings']),('long_system',lambda r:r['system_length']>=1023),('long_event',lambda r:r['event_length']>=1023),('direct_name',lambda r:r['selector']==0),('tracepoint_name',lambda r:r['selector']==8),('custom_name',lambda r:r['selector']==512),('custom_precedes_tracepoint',lambda r:r['selector']==520)]:
  subset=[r for r in rows if pred(r)];assert subset;coverage.append(dict(category=label,original_calls=len(subset),compiled_comparisons=2*len(subset),source_reads=sum(r['source_reads'] for r in subset),errors=0))
 write('coverage.csv',coverage)
 write('attempts.csv',[dict(stage='preflight',raw='results/proto-trace-call-length-20261014-preflight/',outcome='Focused original plus strlen extraction, actual call/class/tracepoint layouts and two loops; no guest'),dict(stage='first KVM pair',raw=str(raw),outcome='368 original/observed native calls and 736 compiled comparisons; every ordered read and continuation phase agrees, unchanged stock limits')])
 print(json.dumps(dict(original_calls=len(rows),compiled_comparisons=len(cases),source_reads=2*sum(r['source_reads'] for r in rows),events=2*sum(r['events'] for r in rows),system_backedges=sum(r['system_length'] for r in rows),event_backedges=sum(r['event_length'] for r in rows),errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()
