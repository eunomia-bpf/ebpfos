#!/usr/bin/env python3
"""Extract nested table/string cuts and signed result preservation from KVM."""
import argparse,csv,gzip,io,json,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--retry',type=Path,required=True);p.add_argument('--prior',type=Path);a=p.parse_args();raw=a.raw;retry=a.retry
 def read(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 def table(root,name):return list(csv.DictReader(io.StringIO(read(root,name))))
 assert all(read(raw,mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 assert read(retry,'compiled/control.rc').strip()=='0'
 native=table(raw,'native/cases.csv');cases=table(raw,'compiled/cases.csv');assert len(native)==1172 and len(cases)==2344
 edges=[]
 for line,n in zip(read(raw,'native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced']==n['expected'] and int(n['errors'])==int(n['input_errors'])==0
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(n['id']) and result==int(n['result'])
  trace=[words[i:i+3] for i in range(3,len(words),3)];assert len(trace)==count==int(n['events'])
  selected=int(n['selected']);visible=int(n['visible']);row=0;cursor=0;row_edges=0;string_edges=0;pairs=0;names=0;values=0
  while cursor<len(trace):
   address,flags,name=trace[cursor];cursor+=1;names+=1
   assert (address,flags)==(64+16*row,528) and row<=visible
   if name==0:
    assert row==visible and selected==-1 and cursor==len(trace) and result==int(n['fallback']);break
   assert 0x100001000<=name<0x100007000 and row<visible
   row_edges+=row>0;j=0
   while True:
    left,right=trace[cursor:cursor+2];cursor+=2;pairs+=1
    assert left[0]==28672+j and right[0]==name-0x100000000+j and left[1]==right[1]==2
    assert 0<=left[2]<256 and 0<=right[2]<256
    if left[2]!=right[2]:row+=1;break
    if left[2]==0:
     assert row==selected
     assert trace[cursor]==[64+row*16+8,8,result];values+=1;cursor+=1;assert cursor==len(trace);break
    string_edges+=1;j+=1
   if selected==row and values:break
  assert names==(visible+1 if selected<0 else selected+1) and values==(selected>=0)
  assert row_edges==int(n['row_backedges']) and string_edges==int(n['string_backedges'])
  edges.append(dict(id=identity,selected=selected,names=names,pairs=pairs,value_reads=values,row_backedges=row_edges,string_backedges=string_edges,events=count,raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];assert c['events']==n['events'] and c['result']==c['oracle']==n['result']
  assert int(c['calls'])==int(c['pending'])+3
  assert sum(int(c[f'phase{i}']) for i in range(1,9))==int(c['pending'])
  assert all(c[f'phase{i}']=='0' for i in range(3,9))
  if c['quantum']=='1':assert c['phase1']==n['row_backedges'] and c['phase2']==n['string_backedges']
 assert table(raw,'compiled/verdict.csv')==[{'cases':'2344','admitted':'2','errors':'0'}]
 original={int(x['quantum']):x for x in table(raw,'compiled/admission.csv')};named={int(x['quantum']):x for x in table(retry,'compiled/admission.csv')}
 assert set(original)=={0,1,16} and set(named)=={1,16}
 assert json.loads(read(raw,'compiled-command.json'))['image_sha256']==json.loads(read(retry,'compiled-command.json'))['image_sha256']
 def stats(log):
  matches=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
  assert matches;result=tuple(map(int,matches[-1]));assert result[1]==1000000;return result
 rows=[];phase_headers={}
 for q,x in original.items():
  log=read(raw,f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=stats(log);evidence=str(raw);log_bytes=len(log.encode())
  if q:
   assert gzip.decompress((raw/f'{q}.o.gz').read_bytes())==gzip.decompress((retry/f'{q}.o.gz').read_bytes())
   full=read(retry,f'compiled/{q}-verifier.log');assert stats(full)==stats(log)
   assert named[q]['rc']==x['rc']=='0' and named[q]['instructions']==x['instructions'] and named[q]['jit_bytes']==x['jit_bytes']
   assert "('constant_lookup_step') is safe for any args" in full
   if q==16:assert "('parser_group_16') is safe for any args" in full
   evidence=str(retry);log_bytes=len(full.encode());rejection=''
  else:
   assert int(x['rc'])<0
   rejection=next(line.strip() for line in log.splitlines() if 'infinite loop detected' in line or 'too complex' in line or 'too large' in line)
  lines=read(raw,f'shape-{q}.log').splitlines();assert 'inlined_calls,1' in lines and 'promoted_locals,0' in lines
  index=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[index+1].split(','))
  assert loops==2 and (remaining,cuts)==((0,2) if q else (2,0)) and record==slots*8
  headers={int(n):name for n,name in re.findall(r'^phase,(\d+),(.+)$','\n'.join(lines),re.M)}
  if q:
   assert len(headers)==2 and record==232 and spills==23
   if phase_headers:assert phase_headers==headers
   phase_headers=headers
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(1172 if q else 0)
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),writes=0,calls=sum(int(c['calls']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,log_bytes=log_bytes,raw=evidence,execution_raw=str(raw) if q else 'unrun'))
 loop_path=raw/'source-loop-analysis.log.gz'
 if not loop_path.exists():
  with tempfile.NamedTemporaryFile(suffix='.bc') as f:
   f.write(gzip.decompress((raw/'0.bc.gz').read_bytes()));f.flush();argv=['opt-18','-passes=print<loops>','-disable-output',f.name]
   run=subprocess.run(argv,capture_output=True);run.check_returncode();loop_path.write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=run.returncode,scope='retained derived unrestricted unit')).encode()+b'\n'+run.stdout+run.stderr))
 root_loops=read(raw,'source-loop-analysis.log').split("Loop info for function 'constant_lookup_step':\n",1)[1].split('Loop info for function',1)[0]
 depths={header:int(depth) for depth,header in re.findall(r'Loop at depth (\d+) containing: %([^,<]+)<header>',root_loops)};assert len(depths)==2
 single=[c for c in cases if c['quantum']=='1'];boundaries=[]
 for phase,header in sorted(phase_headers.items()):
  count=sum(int(c[f'phase{phase}']) for c in single);assert count>0
  boundaries.append(dict(phase=phase,source_loop={1:'next_nonnull_table_row',2:'next_equal_nonzero_string_pair'}[phase],header=header,original_loop_depth=depths[header],executed_backedges=count,cases=sum(int(c[f'phase{phase}'])>0 for c in single),raw=str(raw)))
 coverage=[]
 for label,predicate in [('bool_table_and_sentinel',lambda n:n['kind']=='0'),('empty_duplicate_embedded_nul',lambda n:n['kind']=='1'),('all_nonzero_bytes',lambda n:n['kind']=='2'),('wide_common_prefix',lambda n:n['kind']=='3'),('long_common_prefix',lambda n:n['kind']=='4'),('found',lambda n:int(n['selected'])>=0),('absent',lambda n:int(n['selected'])<0),('empty_table',lambda n:n['visible']=='0'),('negative_result_bits',lambda n:int(n['result'])>=0x80000000)]:
  selected=[n for n in native if predicate(n)];assert selected
  coverage.append(dict(category=label,cases=len(selected),events=sum(int(n['events']) for n in selected),row_backedges=sum(int(n['row_backedges']) for n in selected),string_backedges=sum(int(n['string_backedges']) for n in selected),maximum_events=max(int(n['events']) for n in selected),raw=str(raw)))
 attempts=[]
 if a.prior:
  failure=read(a.prior,'control-build.log');context,diagnostic=failure.split('\n',1)
  assert json.loads(context)['rc']==1 and '-Wsign-compare' in diagnostic and not (a.prior/'native').exists()
  attempts.append(dict(attempt=1,native_rc='unrun',compiled_rc='unrun',diagnostic='controller compilation: signed versus unsigned fixture offset assertion; no guest',raw=str(a.prior)))
 attempts.extend([dict(attempt=2,native_rc=0,compiled_rc=0,diagnostic='original/clone/model and both returning forms execute; compact logs',raw=str(raw)),dict(attempt=3,native_rc='unrun',compiled_rc=0,diagnostic='same exact objects/image; complete named global loads only',raw=str(retry))])

 for name,data in [('measurements.csv',rows),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original-native requests; {len(cases)} compiled comparisons; {sum(int(c["events"]) for c in cases)} ordered reads; zero errors')
if __name__=='__main__':main()
