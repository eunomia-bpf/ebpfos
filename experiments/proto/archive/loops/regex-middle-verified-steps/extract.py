#!/usr/bin/env python3
"""Audit substring callback routing, private source reads and saved values."""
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
 native=table('native/cases.csv');cases=table('compiled/cases.csv');inputs=table('native/inputs.csv');assert len(native)==len(inputs)==636 and len(cases)==1272
 edges=Counter();pending=Counter();rows=[];coverage=Counter();reads=words=0
 for line,n,source in zip(read('native/oracle.txt').splitlines(),native,inputs,strict=True):
  assert all(n[k]=='0' for k in ('model_errors','trace_errors','access_errors','errors')) and n['result']==n['expected']
  values=list(map(int,line.split()));ident,result,count=values[:3];assert ident==int(n['id'])==int(source['id']) and result==int(n['result']) and count==int(n['events']) and len(values)==3+3*count
  text=bytes.fromhex(source['text_hex']);pattern=bytes.fromhex(source['needle_hex']);limit=int(source['limit']);t,r=map(lambda k:int(source[k]),('text_offset','regex_offset'));assert len(text)==int(n['text_bytes']) and len(pattern)==int(n['needle_bytes']) and limit==int(n['limit'])
  hay=text.split(b'\0',1)[0] if not limit else text;extent=len(hay) if not limit else limit if limit>0 else (limit+2**64)
  positions=[i for i in range(len(hay)+1) if i+len(pattern)<=len(hay) and i+len(pattern)<=extent and hay[i:i+len(pattern)]==pattern];wanted=int(not pattern or bool(positions));assert result==wanted
  memory=bytearray(b'\xa5'*8192);memory[t:t+len(text)+1]=text+b'\0';memory[r:r+len(pattern)+1]=pattern+b'\0';trace=[values[i:i+3] for i in range(3,len(values),3)];case_edges=Counter();case_reads=case_words=0
  for off,flags,value in trace:
   if not flags:
    assert value==0 and (1<=off<=4 if limit else 5<=off<=9);case_edges[off]+=1;continue
   assert flags in (2,16);width=flags>>1;assert (t<=off and off+width<=t+len(text)+1) or (r<=off and off+width<=r+len(pattern)+1)
   assert value==int.from_bytes(memory[off:off+width],'little');case_reads+=1;case_words+=width==8
  assert sum(case_edges.values())==int(n['backedges']);edges.update(case_edges);reads+=case_reads;words+=case_words
  after_nul=bool(limit and 0 in text and result and pattern and positions and min(positions)>text.index(0));crossed=bool(limit>0 and pattern and text.find(pattern)>=0 and text.find(pattern)+len(pattern)>limit)
  for label,yes in [('nul_terminated_branch',not limit),('bounded_branch',limit),('negative_count_early_completion',limit<0),('empty_pattern',not pattern),('embedded_nul',0 in text),('match_after_embedded_nul',after_nul),('match_excluded_by_count',crossed),('aliased_pattern',int(n['alias'])>=0),('word_reads',case_words),('miss',not result),('match',result)]:
   if yes:coverage[label]+=1
  rows.append(dict(id=ident,kind=n['kind'],limit=limit,text_bytes=len(text),needle_bytes=len(pattern),alias=n['alias'],result=result,match_after_nul=int(after_nul),reads=case_reads,word_reads=case_words,backedges=sum(case_edges.values()),events=count,errors=0))
 error_cols=('trace_errors','prefix_errors','final_errors','model_errors','result_errors','access_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors')
 for c in cases:
  assert all(c[k]=='0' for k in error_cols)
  limit=int(native[int(c['id'])]['limit']);allowed=range(1,5) if limit else range(5,10)
  assert all(c[f'phase{i}']=='0' for i in range(1,65) if i not in allowed)
  if c['quantum']=='1':assert int(c['pending'])==rows[int(c['id'])]['backedges'];pending.update({i:int(c[f'phase{i}']) for i in range(1,10)})
 assert edges==pending and all(edges[i]>0 for i in range(1,10));assert table('compiled/verdict.csv')==[dict(cases='1272',admitted='2',errors='0')]
 measurements=[]
 for a in table('compiled/admission.csv'):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maxstates,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert a['rc']=='0' and "('regex_middle_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:assert a['rc']=='-7';rejection=next(l.strip() for l in log.splitlines() if 'jumps is too complex' in l)
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==9 and (remaining,cuts)==((0,9) if q else (9,0))
  if q:assert (slots,size,spills)==(83,664,77)
  assert 'actual_inlined_calls,4' in lines;selected=[c for c in cases if int(c['quantum'])==q]
  measurements.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=size,spills=spills,cuts=cuts,remaining_loops=remaining,processed=work,limit=limit,max_states_per_insn=maxstates,total_states=total,peak_states=peak,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),reads=reads if q else 0,word_reads=words if q else 0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));b=selection['blocker'];assert b['callee']=='regex_match_middle' and b['functions']==841 and not selection['previous_measured_readmes'] and b['cause'].startswith('verifier_limit:')
 ir=read('1.ll');start=ir.index('define i64 @regex_middle_step(');body=ir[start:ir.index('\n}',start)];fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 pre=read('shape-1.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  return 'reload word '+str(fields[reload[1]]) if reload else value
 stores={i:set() for i in range(83)}
 for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 write('saved-state.csv',[dict(word=i,byte_offset=8*i,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+source_defs.get(v,definitions.get(v,'')) for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(83)])
 write('source-values.csv',[dict(value=name,expression=expr,raw=str(raw)) for name,expr in source_defs.items()])
 original=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];native_edges=[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')];assert original==native_edges and len(original)==9
 headers=dict(re.findall(r'^phase,(\d+),([^\n]+)',read('shape-1.log'),re.M));purposes=['bounded needle length','bounded next candidate','bounded word comparison','bounded byte comparison','terminated needle length','terminated haystack length','terminated next candidate','terminated word comparison','terminated byte comparison'];boundaries=[]
 for phase,latch,header in original:
  assert headers[phase]==header;block=body.split(header+':',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',block)];n=int(phase);selected=[c for c in cases if c['quantum']=='16'];group_pending=sum(int(c[f'phase{n}']) for c in selected)
  boundaries.append(dict(phase=n,latch=latch,cut_edge='source.edge.'+phase,header=header,purpose=purposes[n-1],header_loaded_words=';'.join(map(str,loaded)),native_edges=edges[n],single_step_pending=pending[n],group_pending=group_pending,resumption='reload selected source header and suspended caller state; completed PHI edge stores precede pending',raw=str(raw)))
 write('boundaries.csv',boundaries);write('priority.csv',[dict(function=b['callee'],wk_run=selection['wk_run'],busybox_paths=b['functions'],cause=b['cause'],original_admission_gain=0,new_operations=0)])
 write('native.csv',rows);write('inputs.csv',inputs);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]);write('coverage.csv',[dict(category=k,original_calls=v,compiled_comparisons=v*2,errors=0) for k,v in sorted(coverage.items())]);write('measurements.csv',measurements)
 write('attempts.csv',[dict(stage='preflight',raw='results/proto-regex-middle-20261014-preflight/',outcome='Focused four-body extraction; exact zero-length dispatch and signed extension inspected; no KVM'),dict(stage='first separate KVM pair',raw=str(raw),outcome='636 native originals and 1272 compiled comparisons match; all nine cut edges executed; unsplit complexity rejection; independent step/group admission')])
 print(json.dumps(dict(original_calls=len(native),compiled_comparisons=len(cases),reads=reads*2,word_reads=words*2,source_backedges=sum(edges.values()),phase_edges=dict(edges),coverage=dict(coverage),errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()
