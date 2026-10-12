#!/usr/bin/env python3
"""Extract measured admission, two executed tree cuts and namespace-write coverage."""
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
 assert len(native)==280 and len(cases)==560
 for n in native:
  assert n['result']==n['traced']==n['expected'] and int(n['errors'])==int(n['input_errors'])==0
  assert int(n['writes'])==int(n['reason']=='3')
  assert int(n['visits'])==(int(n['nodes']) if n['reason'] in ('2','3') else 0)
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];assert c['events']==n['events'] and c['result']==c['oracle']==str(int(n['result'])%(1<<64))
  assert int(c['calls'])==int(c['pending'])+3
  assert sum(int(c[f'phase{i}']) for i in range(1,9))==int(c['pending'])
  if c['quantum']=='1':assert int(c['phase1'])==max(int(n['visits'])-1,0)
 assert table(raw,'compiled/verdict.csv')==[{'cases':'560','admitted':'2','errors':'0'}]
 parent_edges={};pointer_reads={}
 for line in read(raw,'native/oracle.txt').splitlines():
  words=list(map(int,line.split()));identity,result,count=words[:3];n=native[identity]
  trace=[words[i:i+3] for i in range(3,len(words),3)];assert len(trace)==count==int(n['events']) and result==int(n['result'])%(1<<64)
  assert trace[0]==[0,1032,int(n['maximum'])] and sum(e[0]==0 for e in trace)==1
  writes=[];visits=[];up=0;ptrs=0
  for i,(address,flags,value) in enumerate(trace):
   if flags==264:
    assert address==412 and value==int(n['final_pending']) and i+1==len(trace);writes.append(value)
   elif flags==528:
    ptrs+=1;node,field=divmod(address-1024,320);assert 1<=node<=int(n['nodes']) and field in (16,96,112)
    assert value==0 or 0x100000000<=value<0x100000000+165504
    if field==96:visits.append(node)
    if field==112:
     assert trace[i+1][0]==1024+node*320+16 and trace[i+1][1]==528
     up+=value==trace[i+1][2]+96
   else:assert flags in (8,1032) and address in (0,408,412)
  assert len(writes)==int(n['writes']) and len(visits)==int(n['visits']) and len(set(visits))==len(visits)
  if n['reason'] in ('2','3'):assert set(visits)==set(range(1,int(n['nodes'])+1))
  parent_edges[identity]=up;pointer_reads[identity]=ptrs
 for c in cases:
  if c['quantum']=='1':assert int(c['phase2'])==parent_edges[int(c['id'])]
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
   assert "('mount_count_step') is safe for any args" in full
   if q==16:assert "('parser_group_16') is safe for any args" in full
   independent=1;evidence=str(retry);log_bytes=len(full.encode())
  else:assert x['rc']=='-7' and 'The sequence of 8193 jumps is too complex.' in log
  lines=read(raw,f'shape-{q}.log').splitlines();assert 'inlined_calls,0' in lines and 'promoted_locals,0' in lines
  index=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[index+1].split(','))
  assert loops==2 and (remaining,cuts)==((0,2) if q else (2,0)) and record==slots*8
  headers={int(n):name for n,name in re.findall(r'^phase,(\d+),(.+)$','\n'.join(lines),re.M)}
  if q:
   assert len(headers)==2 and record==208 and spills==20
   if phase_headers:assert phase_headers==headers
   phase_headers=headers
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(280 if q else 0)
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),writes=sum(int(n['writes']) for n in native) if q else 0,calls=sum(int(c['calls']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection='The sequence of 8193 jumps is too complex.' if not q else '',log_bytes=log_bytes,raw=evidence,execution_raw=str(raw) if q else 'unrun'))
 loop_path=raw/'source-loop-analysis.log.gz'
 if not loop_path.exists():
  with tempfile.NamedTemporaryFile(suffix='.bc') as f:
   f.write(gzip.decompress((raw/'0.bc.gz').read_bytes()));f.flush();argv=['opt-18','-passes=print<loops>','-disable-output',f.name]
   run=subprocess.run(argv,capture_output=True);run.check_returncode()
   loop_path.write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=run.returncode,scope='read-only LoopInfo on retained derived unrestricted unit')).encode()+b'\n'+run.stdout+run.stderr))
 depths={header:int(depth) for depth,header in re.findall(r'Loop at depth (\d+) containing: %([^,<]+)<header>',read(raw,'source-loop-analysis.log'))};assert len(depths)==2
 single=[c for c in cases if c['quantum']=='1'];labels={1:'subtree_next_mount',2:'parent_climb'}
 boundaries=[]
 for phase,header in sorted(phase_headers.items()):
  count=sum(int(c[f'phase{phase}']) for c in single);assert count>0
  boundaries.append(dict(phase=phase,source_loop=labels[phase],header=header,original_loop_depth=depths[header],executed_backedges=count,cases=sum(int(c[f'phase{phase}'])>0 for c in single),raw=str(raw)))
 coverage=[]
 for reason,label in enumerate(('current_count_at_limit','pending_count_at_limit','subtree_exceeds_remaining','accepted_subtree')):
  selected=[n for n in native if int(n['reason'])==reason];assert selected
  coverage.append(dict(exit=label,cases=len(selected),visits=sum(int(n['visits']) for n in selected),parent_backedges=sum(parent_edges[int(n['id'])] for n in selected),pointer_reads=sum(pointer_reads[int(n['id'])] for n in selected),output_writes=sum(int(n['writes']) for n in selected),maximum_trace=max(int(n['events']) for n in selected),raw=str(raw)))
 attempts=[dict(attempt=1,native_rc=0,compiled_rc=0,diagnostic='canonical original/clone/model and both returning forms execute; compact logs',raw=str(raw)),dict(attempt=2,native_rc='unrun',compiled_rc=0,diagnostic='exact positive objects/image; complete named loads only; no source execution',raw=str(retry))]
 for name,data in [('measurements.csv',rows),('boundaries.csv',boundaries),('coverage.csv',coverage),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original-native requests; {len(cases)} compiled comparisons; two executed cuts; {sum(int(c["events"]) for c in cases)} ordered reads/writes; zero errors')
if __name__=='__main__':main()
