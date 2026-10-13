#!/usr/bin/env python3
"""Extract the actual specialized selection, ordered filters and saved winner."""
import argparse,csv,gzip,io,json,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--retry',type=Path,required=True);a=p.parse_args();raw=a.raw;retry=a.retry
 def read(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 def table(root,name):return list(csv.DictReader(io.StringIO(read(root,name))))
 assert all(read(raw,mode+'/control.rc').strip()=='0' for mode in ('native','compiled')) and read(retry,'compiled/control.rc').strip()=='0'
 native=table(raw,'native/cases.csv');cases=table(raw,'compiled/cases.csv');assert len(native)==3563 and len(cases)==7126
 edges=[]
 for line,n in zip(read(raw,'native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced']==n['expected'] and int(n['errors'])==int(n['input_errors'])==0
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(n['id']) and result==int(n['result'])
  trace=[words[i:i+3] for i in range(3,len(words),3)];assert len(trace)==count==int(n['events'])
  states=int(n['count']);assert states<=10
  assert trace[0]==[64+1064,8,states&0xffffffff]
  cursor=1;winner=0;best=0;disabled_skips=latency_skips=timer_skips=updates=latency_reads=flag_reads=0
  for index in range(1,max(1,states)):
   event=trace[cursor];cursor+=1;assert event[:2]==[1280+48+index*48,16]
   if event[2]:disabled_skips+=1;continue
   event=trace[cursor];cursor+=1;assert event[:2]==[64+24+index*104+48,16];latency=event[2];latency_reads+=1
   if latency<=best or latency>int(n['limit']):latency_skips+=1;continue
   event=trace[cursor];cursor+=1;assert event[:2]==[64+24+index*104+64,8];flag_reads+=1
   if event[2]&4:timer_skips+=1;continue
   best=latency;winner=index;updates+=1
  visits=max(0,states-1);assert cursor==count and winner==result and best==int(n['selected_latency']) and visits==int(n['visits'])
  assert disabled_skips+latency_skips+timer_skips+updates==visits and latency_reads==visits-disabled_skips
  edges.append(dict(id=identity,count=states,kind=n['kind'],pattern=n['pattern'],mode=n['mode'],result=result,selected_latency=best,visits=visits,backedges=max(0,visits-1),disabled_skips=disabled_skips,latency_skips=latency_skips,timer_skips=timer_skips,updates=updates,latency_reads=latency_reads,flag_reads=flag_reads,events=count,raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];assert c['events']==n['events'] and c['result']==c['oracle']==n['result']
  assert int(c['calls'])==int(c['pending'])+3
  assert sum(int(c[f'phase{i}']) for i in range(1,9))==int(c['pending']) and all(c[f'phase{i}']=='0' for i in range(2,9))
  if c['quantum']=='1':assert int(c['phase1'])==e['backedges']
  if c['quantum']=='16':assert c['pending']=='0'
 assert table(raw,'compiled/verdict.csv')==[{'cases':'7126','admitted':'2','errors':'0'}]
 original={int(x['quantum']):x for x in table(raw,'compiled/admission.csv')};named={int(x['quantum']):x for x in table(retry,'compiled/admission.csv')}
 assert set(original)=={0,1,16} and set(named)=={1,16}
 assert json.loads(read(raw,'compiled-command.json'))['image_sha256']==json.loads(read(retry,'compiled-command.json'))['image_sha256']
 def stats(log):
  matches=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
  assert matches;result=tuple(map(int,matches[-1]));assert result[1]==1000000;return result
 rows=[];header=None
 for q,x in original.items():
  log=read(raw,f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=stats(log);evidence=str(raw);log_bytes=len(log.encode())
  if q:
   assert gzip.decompress((raw/f'{q}.o.gz').read_bytes())==gzip.decompress((retry/f'{q}.o.gz').read_bytes())
   full=read(retry,f'compiled/{q}-verifier.log');assert stats(full)==stats(log)
   assert named[q]['rc']==x['rc']=='0' and named[q]['instructions']==x['instructions'] and named[q]['jit_bytes']==x['jit_bytes']
   assert "('idle_deepest_step') is safe for any args" in full
   if q==16:assert "('parser_group_16') is safe for any args" in full
   evidence=str(retry);log_bytes=len(full.encode());rejection=''
  else:
   assert int(x['rc'])<0;rejection=next(line.strip() for line in log.splitlines() if 'infinite loop detected' in line or 'too complex' in line or 'too large' in line)
  lines=read(raw,f'shape-{q}.log').splitlines();assert 'inlined_calls,0' in lines and 'promoted_locals,0' in lines
  assert all(v in lines for v in ('driver_bytes,1088','device_bytes,640','state_bytes,104','usage_bytes,48'))
  index=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[index+1].split(','))
  assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0)) and record==slots*8
  headers={int(n):name for n,name in re.findall(r'^phase,(\d+),(.+)$','\n'.join(lines),re.M)}
  if q:
   assert len(headers)==1 and record==192 and spills==18
   if header:assert header==headers[1]
   header=headers[1]
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(3563 if q else 0)
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),writes=0,calls=sum(int(c['calls']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,log_bytes=log_bytes,raw=evidence,execution_raw=str(raw) if q else 'unrun'))
 loop_path=raw/'source-loop-analysis.log.gz'
 if not loop_path.exists():
  with tempfile.NamedTemporaryFile(suffix='.bc') as f:
   f.write(gzip.decompress((raw/'0.bc.gz').read_bytes()));f.flush();argv=['opt-18','-passes=print<loops>','-disable-output',f.name]
   run=subprocess.run(argv,capture_output=True);run.check_returncode();loop_path.write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=run.returncode,scope='retained selected unrestricted unit')).encode()+b'\n'+run.stdout+run.stderr))
 root_loops=read(raw,'source-loop-analysis.log').split("Loop info for function 'idle_deepest_step':\n",1)[1].split('Loop info for function',1)[0]
 depths={h:int(d) for d,h in re.findall(r'Loop at depth (\d+) containing: %([^,<]+)<header>',root_loops)};assert depths=={header:1}
 count=sum(int(c['phase1']) for c in cases if c['quantum']=='1');assert count==sum(e['backedges'] for e in edges)
 boundaries=[dict(phase=1,source_loop='next_state_with_saved_best_latency_and_index',header=header,original_loop_depth=1,executed_backedges=count,cases=sum(int(c['phase1'])>0 for c in cases if c['quantum']=='1'),raw=str(raw))]
 coverage=[]
 selectors=[('selection_grid',lambda n:n['kind']=='0'),('all_flag_bits',lambda n:n['kind']=='1'),('disable_word_width',lambda n:n['kind']=='2'),('nonpositive_count_diagnostic',lambda n:n['kind']=='3'),('fallback_zero',lambda n:n['result']=='0'),('earliest_maximum_tie',lambda n:int(n['ties'])>1),('unsigned_high_latency',lambda n:int(n['selected_latency'])>=0x8000000000000000),('exact_latency_limit',lambda n:int(n['selected_latency'])>0 and n['selected_latency']==n['limit']),('ten_slot_scan',lambda n:n['count']=='10')]
 for label,predicate in selectors:
  selected=[edges[int(n['id'])] for n in native if predicate(n)];assert selected
  coverage.append(dict(category=label,cases=len(selected),visits=sum(n['visits'] for n in selected),events=sum(n['events'] for n in selected),backedges=sum(n['backedges'] for n in selected),disabled_skips=sum(n['disabled_skips'] for n in selected),latency_skips=sum(n['latency_skips'] for n in selected),timer_skips=sum(n['timer_skips'] for n in selected),updates=sum(n['updates'] for n in selected),raw=str(raw)))
 attempts=[dict(attempt=1,native_rc=0,compiled_rc=0,diagnostic='actual three-argument original/clone/ranked candidate model and both returning forms execute',raw=str(raw)),dict(attempt=2,native_rc='unrun',compiled_rc=0,diagnostic='same exact objects/image; named global loads only',raw=str(retry))]
 for name,data in [('measurements.csv',rows),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original-native requests; {len(cases)} compiled comparisons; {sum(int(c["events"]) for c in cases)} ordered reads; zero errors')
if __name__=='__main__':main()
