#!/usr/bin/env python3
"""Extract one readonly allocator closure and its population restarts."""
import argparse,csv,gzip,io,json,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--retry',type=Path,required=True);a=p.parse_args();raw=a.raw;retry=a.retry
 def read(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 def table(root,name):return list(csv.DictReader(io.StringIO(read(root,name))))
 assert all(read(raw,mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 assert read(retry,'compiled/control.rc').strip()=='0'
 native=table(raw,'native/cases.csv');cases=table(raw,'compiled/cases.csv')
 assert len(native)==2688 and len(cases)==5376
 for n in native:
  assert n['result']==n['traced']==n['expected'] and int(n['errors'])==int(n['input_errors'])==0
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];assert c['reads']==n['reads'] and c['result']==c['oracle']==str(int(n['result'])%(1<<64))
  assert int(c['calls'])==int(c['pending'])+3
  assert sum(int(c[f'phase{i}']) for i in range(1,9))==int(c['pending'])
  if c['quantum']=='1':assert int(c['phase2'])==int(n['outer_edges'])
 assert table(raw,'compiled/verdict.csv')==[{'cases':'5376','admitted':'2','errors':'0'}]
 bitmap_reads={};bitmap_words={}
 for line in read(raw,'native/oracle.txt').splitlines():
  words=list(map(int,line.split()));identity,result,count=words[:3];n=native[identity]
  trace=[words[i:i+3] for i in range(3,len(words),3)];assert len(trace)==count==int(n['reads']) and result==int(n['result'])
  population=[]
  for address,flags,value in trace:
   if flags==528:assert address==80 and value==0x100000100
   elif flags==16:
    assert 120<=address<120+((int(n['blocks'])+63)//64)*8 and (address-120)%8==0
    population.append((address-120)//8)
   else:
    assert flags==8 and (address in (20,24,28,32,44,108) or 256<=address<256+int(n['blocks'])*32)
    assert 0<=value<2**32
  bitmap_reads[identity]=len(population);bitmap_words[identity]=set(population)
  if n['pop_only']=='0':assert not population
  if n['reason']=='0':assert count==2 and [event[0] for event in trace]==[32,28]
 original={int(x['quantum']):x for x in table(raw,'compiled/admission.csv')};named={int(x['quantum']):x for x in table(retry,'compiled/admission.csv')}
 assert set(original)=={0,1,16} and set(named)=={1,16}
 assert json.loads(read(raw,'compiled-command.json'))['image_sha256']==json.loads(read(retry,'compiled-command.json'))['image_sha256']
 def stats(log):
  matches=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
  assert matches;result=tuple(map(int,matches[-1]));assert result[1]==1000000;return result
 rows=[];phase_headers={}
 for q,x in original.items():
  log=read(raw,f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=stats(log);evidence=str(raw);log_bytes=len(log.encode());independent=0
  if q:
   assert gzip.decompress((raw/f'{q}.o.gz').read_bytes())==gzip.decompress((retry/f'{q}.o.gz').read_bytes())
   full=read(retry,f'compiled/{q}-verifier.log');assert stats(full)==stats(log)
   assert named[q]['rc']==x['rc']=='0' and named[q]['instructions']==x['instructions'] and named[q]['jit_bytes']==x['jit_bytes']
   assert "('find_fit_step') is safe for any args" in full
   if q==16:assert "('parser_group_16') is safe for any args" in full
   independent=1;evidence=str(retry);log_bytes=len(full.encode())
  else:assert x['rc']=='-22' and 'infinite loop detected at insn' in log
  lines=read(raw,f'shape-{q}.log').splitlines();assert 'inlined_calls,4' in lines and 'promoted_locals,2' in lines
  index=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[index+1].split(','))
  assert loops==5 and (remaining,cuts)==((0,5) if q else (5,0)) and record==slots*8
  headers={int(n):name for n,name in re.findall(r'^phase,(\d+),(.+)$','\n'.join(lines),re.M)}
  if q:
   assert len(headers)==5 and record==1216 and spills==146
   if phase_headers:assert phase_headers==headers
   phase_headers=headers
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(2688 if q else 0)
  rejection=next((line.strip() for line in log.splitlines() if 'infinite loop detected at insn' in line),'') if not q else ''
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(q==16),cases=len(selected),reads=sum(int(c['reads']) for c in selected),calls=sum(int(c['calls']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,log_bytes=log_bytes,raw=evidence,execution_raw=str(raw) if q else 'unrun'))
 loop_path=raw/'source-loop-analysis.log.gz'
 if not loop_path.exists():
  with tempfile.NamedTemporaryFile(suffix='.bc') as f:
   f.write(gzip.decompress((raw/'0.bc.gz').read_bytes()));f.flush();argv=['opt-18','-passes=print<loops>','-disable-output',f.name]
   run=subprocess.run(argv,capture_output=True);run.check_returncode()
   loop_path.write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=run.returncode,scope='read-only LoopInfo on the retained derived unrestricted unit')).encode()+b'\n'+run.stdout+run.stderr))
 depths={header:int(depth) for depth,header in re.findall(r'Loop at depth (\d+) containing: %([^,<]+)<header>',read(raw,'source-loop-analysis.log'))};assert len(depths)==5
 single=[c for c in cases if c['quantum']=='1'];labels={1:'initial_fit_scan',2:'population_retry',3:'find_zero_page',4:'find_populated_page',5:'resumed_fit_scan'}
 boundaries=[]
 for phase,header in sorted(phase_headers.items()):
  count=sum(int(c[f'phase{phase}']) for c in single);assert count>0
  boundaries.append(dict(phase=phase,source_loop=labels[phase],header=header,original_loop_depth=depths[header],executed_backedges=count,cases=sum(int(c[f'phase{phase}'])>0 for c in single),raw=str(raw)))
 coverage=[]
 for reason,label in {0:'global_hint_refuses',1:'search_exhausted',2:'population_check_skipped',3:'populated_window_found'}.items():
  selected=[n for n in native if int(n['reason'])==reason]
  coverage.append(dict(model_exit=label,cases=len(selected),negative_results=sum(int(n['result'])==-1 for n in selected),reads=sum(int(n['reads']) for n in selected),population_word_reads=sum(bitmap_reads[int(n['id'])] for n in selected),window_rejections=sum(int(n['rejected']) for n in selected),outer_backedges=sum(int(n['outer_edges']) for n in selected),crosses_population_word=sum(len(bitmap_words[int(n['id'])])>1 for n in selected),largest_trace=max(int(n['reads']) for n in selected),raw=str(raw)))
 attempts=[dict(attempt=1,control_build_rc=0,native_rc=0,compiled_rc=0,diagnostic='real closure and existing TZCNT/cttz lowering; compact logs; both returning forms execute',raw=str(raw)),dict(attempt=2,control_build_rc=0,native_rc='unrun',compiled_rc=0,diagnostic='full logs name step and group; same exact two objects and image, no source entry executes',raw=str(retry))]
 for name,data in [('measurements.csv',rows),('boundaries.csv',boundaries),('coverage.csv',coverage),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original-native requests; {len(cases)} compiled comparisons; five executed cuts; {sum(int(c["reads"]) for c in cases)} ordered reads; zero errors')
if __name__=='__main__':main()
