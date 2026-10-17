#!/usr/bin/env python3
"""Extract one fit scan's numeric bounds and separate native comparisons."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--retry',type=Path,required=True);args=p.parse_args();raw=args.raw;retry=args.retry
 def read(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 def table(root,name):return list(csv.DictReader(io.StringIO(read(root,name))))
 assert all(read(raw,mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 assert read(retry,'compiled/control.rc').strip()=='0'
 native=table(raw,'native/cases.csv');cases=table(raw,'compiled/cases.csv')
 assert len(native)==2628 and len(cases)==16316
 for n in native:
  assert n['offset']==n['traced_offset']==n['expected_offset'] and n['bits']==n['traced_bits']==n['expected_bits']
  assert int(n['errors'])==int(n['input_errors'])==0
  alignment=int(n['alignment']);assert 1<=int(n['request'])<=8192 and 1<=alignment<=1024 and alignment&(alignment-1)==0
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];assert all(c[k]==n[k] for k in ('offset','bits','events','writes'))
  assert int(c['calls'])==int(c['pending'])+3  # completion, done, invalid
 assert table(raw,'compiled/verdict.csv')==[{'cases':'16316','admitted':'7','errors':'0'}]
 # Replay all writes and output loads. The final write on exhaustion resets
 # the offset to the chunk end; the source may retain an insufficient size.
 for line in read(raw,'native/oracle.txt').splitlines():
  words=list(map(int,line.split()));identity,offset,bits,count=words[:4];n=native[identity]
  trace=[words[i:i+3] for i in range(4,len(words),3)];assert len(trace)==count==int(n['events'])
  outputs={128:int(n['start'])*1024+int(n['within']),132:0xf1234567};writes=0
  for address,flags,value in trace:
   if flags&256:
    assert address in outputs and flags==264 and 0<=value<2**32
    outputs[address]=value;writes+=1
   elif address in outputs:assert flags==8 and value==outputs[address]
   elif flags&512:assert address==80 and flags==528 and value==0x100000100
   else:
    assert flags==8 and (address==108 or 256<=address<256+int(n['blocks'])*32)
    assert 0<=value<2**32
  assert outputs=={128:offset,132:bits} and writes==int(n['writes'])
  assert trace[:2]==[[128,8,int(n['start'])*1024+int(n['within'])],[132,264,0]]
  if n['exit_kind']=='5':assert count==4 and bits==0 and trace[-1]==[128,264,int(n['blocks'])*1024]
 original={int(a['variant']):a for a in table(raw,'compiled/admission.csv')}
 named={int(a['variant']):a for a in table(retry,'compiled/admission.csv')}
 assert set(original)=={0,512,2512,1512,1032,1008,1,16} and set(named)==set(original)-{0}
 assert json.loads(read(raw,'compiled-command.json'))['image_sha256']==json.loads(read(retry,'compiled-command.json'))['image_sha256']
 def stats(log):
  matches=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
  assert matches;result=tuple(map(int,matches[-1]));assert result[1]==1000000;return result
 rows=[]
 for variant,a in original.items():
  log=read(raw,f'compiled/{variant}-verifier.log');work,limit,maximum,total,peak=stats(log);evidence=str(raw);independent=0;log_bytes=len(log.encode())
  if variant in named:
   assert gzip.decompress((raw/f'{variant}.o.gz').read_bytes())==gzip.decompress((retry/f'{variant}.o.gz').read_bytes())
   full=read(retry,f'compiled/{variant}-verifier.log');assert stats(full)==stats(log)
   assert named[variant]['rc']==a['rc']=='0' and named[variant]['instructions']==a['instructions'] and named[variant]['jit_bytes']==a['jit_bytes']
   assert "('region_scan') is safe for any args" in full
   if variant==16:assert "('parser_group_16') is safe for any args" in full
   independent=1;evidence=str(retry);log_bytes=len(full.encode())
  else:assert a['rc']=='-7' and '8193 jumps is too complex' in log
  lines=read(raw,f'shape-{variant}.log').splitlines();label=lines.index('variant,capacity,index_bound,request_bound,alignment_bound,source_loops,remaining_loops,record_bytes')
  v,capacity,index_bound,request_bound,alignment_bound,source_loops,remaining_loops,record=map(int,lines[label+1].split(','))
  assert v==variant and source_loops==1 and remaining_loops==(0 if variant in (1,16) else 1)
  cuts=0;spills=0
  if variant in (1,16):
   label=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,r,s,l,cuts,spills=map(int,lines[label+1].split(','));assert r==record and cuts==1 and l==0 and s==1
  else:assert record==48
  selected=[c for c in cases if int(c['variant'])==variant]
  eligible=[n for n in native if int(n['blocks'])<=capacity] if capacity else native
  assert len(selected)==(len(eligible) if int(a['rc'])==0 else 0)
  events=sum(int(c['events']) for c in selected);writes=sum(int(c['writes']) for c in selected)
  rows.append(dict(variant=variant,form='unrestricted' if not variant else 'returning_group' if variant==16 else 'returning_step' if variant==1 else 'bounded_loop',capacity=capacity,index_bound=index_bound,request_bound=request_bound,alignment_bound=alignment_bound,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=record,spills=spills,source_loops=source_loops,remaining_loops=remaining_loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_scan=independent,cases=len(selected),events=events,reads=events-writes,writes=writes,pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),errors=0,rejection='The sequence of 8193 jumps is too complex.' if int(a['rc']) else '',log_bytes=log_bytes,raw=evidence,execution_raw=str(raw) if selected else 'unrun'))
 coverage=[]
 exits={0:'no_fit',1:'interior_first_free',2:'interior_scan_end',3:'suffix',4:'aggregate_fit',5:'zero_iteration'}
 for kind,label in exits.items():
  selected=[n for n in native if int(n['exit_kind'])==kind]
  coverage.append(dict(model_exit=label,cases=len(selected),events=sum(int(n['events']) for n in selected),writes=sum(int(n['writes']) for n in selected),discarded_candidate=sum(int(n['discarded'])>0 for n in selected),remaining_bits_on_failure=sum(kind==0 and int(n['bits'])>0 for n in selected),unaligned_search_start=sum(kind in (1,2) and int(n['offset'])%int(n['alignment'])!=0 for n in selected),wider_than_request=sum(kind in (1,2) and int(n['bits'])>int(n['request']) for n in selected),largest_result=max(int(n['bits']) for n in selected),largest_trace=max(int(n['events']) for n in selected),raw=str(raw)))
 early_report=retry/'extraction-early.json.gz'
 if early_report.exists():
  early=json.loads(gzip.decompress(early_report.read_bytes()));assert early['returncode']==1 and early['error']=='FileNotFoundError'
 attempts=[dict(attempt=1,control_build_rc=0,native_rc=0,compiled_rc=0,early_report_read_rc='unrun',diagnostic='compact logs preserve all eight work summaries; seven admitted forms execute separate native comparisons',raw=str(raw)),dict(attempt=2,control_build_rc=0,native_rc='unrun',compiled_rc=0,early_report_read_rc=1 if early_report.exists() else 'unrun',diagnostic='full logs name scan and observers; exact seven admitted objects, no source execution; final extraction passes',raw=str(retry))]
 for name,data in [('measurements.csv',rows),('coverage.csv',coverage),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original-native requests; {len(cases)} compiled comparisons; {sum(int(c["events"]) for c in cases)} ordered events; zero errors')
if __name__=='__main__':main()
