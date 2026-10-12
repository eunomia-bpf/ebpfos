#!/usr/bin/env python3
"""Extract measured admission, one decimal loop cut, strict overflow and signed length."""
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
 assert len(native)==3026 and len(cases)==6052
 for n in native:
  assert n['result']==n['traced']==n['expected'] and int(n['errors'])==int(n['input_errors'])==0
  assert 0<=int(n['result'])<=0xffffffff
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];assert c['events']==n['events'] and c['result']==c['oracle']==n['result']
  assert int(c['calls'])==int(c['pending'])+3
  assert sum(int(c[f'phase{i}']) for i in range(1,9))==int(c['pending'])
  if c['quantum']=='1':assert int(c['phase1'])==int(n['backedges'])
 assert table(raw,'compiled/verdict.csv')==[{'cases':'6052','admitted':'2','errors':'0'}]
 byte_reads={}
 for line in read(raw,'native/oracle.txt').splitlines():
  words=list(map(int,line.split()));identity,result,count=words[:3];n=native[identity]
  trace=[words[i:i+3] for i in range(3,len(words),3)];assert len(trace)==count==int(n['events']) and result==int(n['result'])
  assert trace[:2]==[[72,528,0x100000080],[68,8,int(n['declared'])]]
  positions=[]
  for address,flags,value in trace[2:]:
   assert flags==2 and 128<=address<4224 and 0<=value<256;positions.append(address-128)
  leading=0<int(n['declared'])<0x80000000 and int(n['declared'])>1
  expected=([0] if leading else [])+list(range(int(n['visits'])))
  assert positions==expected;byte_reads[identity]=len(positions)
  if n['reason']=='0':assert leading and positions==[0] and trace[-1][2]==48
  if n['reason']=='3':assert int(n['result'])!=0xffffffff and int(n['backedges'])==int(n['visits'])-1
  elif n['reason']!='0':assert int(n['result'])==0xffffffff and int(n['backedges'])==int(n['visits'])-1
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
   assert "('proc_name_step') is safe for any args" in full
   if q==16:assert "('parser_group_16') is safe for any args" in full
   independent=1;evidence=str(retry);log_bytes=len(full.encode())
  else:assert x['rc']=='-7' and 'The sequence of 8193 jumps is too complex.' in log
  lines=read(raw,f'shape-{q}.log').splitlines();assert 'inlined_calls,0' in lines and 'promoted_locals,0' in lines
  index=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[index+1].split(','))
  assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0)) and record==slots*8
  headers={int(n):name for n,name in re.findall(r'^phase,(\d+),(.+)$','\n'.join(lines),re.M)}
  if q:
   assert len(headers)==1 and record==152 and spills==13
   if phase_headers:assert phase_headers==headers
   phase_headers=headers
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(3026 if q else 0)
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),writes=0,calls=sum(int(c['calls']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection='The sequence of 8193 jumps is too complex.' if not q else '',log_bytes=log_bytes,raw=evidence,execution_raw=str(raw) if q else 'unrun'))
 loop_path=raw/'source-loop-analysis.log.gz'
 if not loop_path.exists():
  with tempfile.NamedTemporaryFile(suffix='.bc') as f:
   f.write(gzip.decompress((raw/'0.bc.gz').read_bytes()));f.flush();argv=['opt-18','-passes=print<loops>','-disable-output',f.name]
   run=subprocess.run(argv,capture_output=True);run.check_returncode()
   loop_path.write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=run.returncode,scope='read-only LoopInfo on retained derived unrestricted unit')).encode()+b'\n'+run.stdout+run.stderr))
 depths={header:int(depth) for depth,header in re.findall(r'Loop at depth (\d+) containing: %([^,<]+)<header>',read(raw,'source-loop-analysis.log'))};assert len(depths)==1
 single=[c for c in cases if c['quantum']=='1'];labels={1:'next_decimal_digit'}
 boundaries=[]
 for phase,header in sorted(phase_headers.items()):
  count=sum(int(c[f'phase{phase}']) for c in single);assert count>0
  boundaries.append(dict(phase=phase,source_loop=labels[phase],header=header,original_loop_depth=depths[header],executed_backedges=count,cases=sum(int(c[f'phase{phase}'])>0 for c in single),raw=str(raw)))
 coverage=[]
 for reason,label in enumerate(('leading_zero','non_digit','strict_prefix_limit','accepted')):
  selected=[n for n in native if int(n['reason'])==reason];assert selected
  coverage.append(dict(category=label,cases=len(selected),visits=sum(int(n['visits']) for n in selected),backedges=sum(int(n['backedges']) for n in selected),byte_reads=sum(byte_reads[int(n['id'])] for n in selected),maximum_visits=max(int(n['visits']) for n in selected),maximum_result=max(int(n['result']) for n in selected),raw=str(raw)))
 for label,predicate in [('declared_zero',lambda n:n['declared']=='0'),('high_bit_length',lambda n:int(n['declared'])>=0x80000000),('normal_length',lambda n:0<int(n['declared'])<0x80000000),('wrapped_zero_run',lambda n:n['kind']=='4' and n['variant']=='1')]:
  selected=[n for n in native if predicate(n)];assert selected
  coverage.append(dict(category=label,cases=len(selected),visits=sum(int(n['visits']) for n in selected),backedges=sum(int(n['backedges']) for n in selected),byte_reads=sum(byte_reads[int(n['id'])] for n in selected),maximum_visits=max(int(n['visits']) for n in selected),maximum_result=max(int(n['result']) for n in selected),raw=str(raw)))
 attempts=[dict(attempt=1,native_rc=0,compiled_rc=0,diagnostic='canonical original/clone/model and both returning forms execute; compact logs',raw=str(raw)),dict(attempt=2,native_rc='unrun',compiled_rc=0,diagnostic='exact positive objects/image; complete named loads only; no source execution',raw=str(retry))]
 for name,data in [('measurements.csv',rows),('boundaries.csv',boundaries),('coverage.csv',coverage),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original-native requests; {len(cases)} compiled comparisons; one executed cut; {sum(int(c["events"]) for c in cases)} ordered reads/writes; zero errors')
if __name__=='__main__':main()
