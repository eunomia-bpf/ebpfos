#!/usr/bin/env python3
"""Extract measured admission, three executed cuts and output-write coverage."""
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
 assert len(native)==3035 and len(cases)==6070
 for n in native:
  assert n['result']==n['traced']==n['expected'] and int(n['errors'])==int(n['input_errors'])==0
  assert int(n['writes'])==2*(int(n['larger'])+int(n['zero_ties'])+int(n['better_ties']))
  assert int(n['retries'])==sum(int(n[k]) for k in ('larger','zero_ties','better_ties','kept_ties','smaller'))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];assert c['events']==n['events'] and c['result']==c['oracle']==n['result']
  assert int(c['calls'])==int(c['pending'])+3
  assert sum(int(c[f'phase{i}']) for i in range(1,9))==int(c['pending'])
  if c['quantum']=='1':assert int(c['phase1'])==int(n['retries'])
 assert table(raw,'compiled/verdict.csv')==[{'cases':'6070','admitted':'2','errors':'0'}]
 bitmap_reads={};bitmap_words={}
 for line in read(raw,'native/oracle.txt').splitlines():
  words=list(map(int,line.split()));identity,result,count=words[:3];n=native[identity]
  trace=[words[i:i+3] for i in range(3,len(words),3)];assert len(trace)==count==int(n['events']) and result==int(n['result'])
  reads=[];writes=[]
  for address,flags,value in trace:
   assert flags in (16,272) and address%8==0
   if flags==272:
    assert address in (8192,8200);writes.append((address,value))
   elif address not in (8192,8200):
    assert address<((int(n['size'])+63)//64)*8;reads.append(address//8)
  assert len(writes)==int(n['writes'])
  assert all(writes[i][0]==(8192 if i%2==0 else 8200) for i in range(len(writes)))
  if writes:assert (writes[-2][1],writes[-1][1])==(int(n['off']),int(n['bits']))
  bitmap_reads[identity]=len(reads);bitmap_words[identity]=set(reads)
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
   assert "('zero_area_step') is safe for any args" in full
   if q==16:assert "('parser_group_16') is safe for any args" in full
   independent=1;evidence=str(retry);log_bytes=len(full.encode())
  else:assert x['rc']=='-7' and 'The sequence of 8193 jumps is too complex.' in log
  lines=read(raw,f'shape-{q}.log').splitlines();assert 'inlined_calls,2' in lines and 'promoted_locals,0' in lines
  index=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[index+1].split(','))
  assert loops==3 and (remaining,cuts)==((0,3) if q else (3,0)) and record==slots*8
  headers={int(n):name for n,name in re.findall(r'^phase,(\d+),(.+)$','\n'.join(lines),re.M)}
  if q:
   assert len(headers)==3 and record==352 and spills==38
   if phase_headers:assert phase_headers==headers
   phase_headers=headers
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(3035 if q else 0)
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),writes=sum(int(n['writes']) for n in native) if q else 0,calls=sum(int(c['calls']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection='The sequence of 8193 jumps is too complex.' if not q else '',log_bytes=log_bytes,raw=evidence,execution_raw=str(raw) if q else 'unrun'))
 loop_path=raw/'source-loop-analysis.log.gz'
 if not loop_path.exists():
  with tempfile.NamedTemporaryFile(suffix='.bc') as f:
   f.write(gzip.decompress((raw/'0.bc.gz').read_bytes()));f.flush();argv=['opt-18','-passes=print<loops>','-disable-output',f.name]
   run=subprocess.run(argv,capture_output=True);run.check_returncode()
   loop_path.write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=run.returncode,scope='read-only LoopInfo on retained derived unrestricted unit')).encode()+b'\n'+run.stdout+run.stderr))
 depths={header:int(depth) for depth,header in re.findall(r'Loop at depth (\d+) containing: %([^,<]+)<header>',read(raw,'source-loop-analysis.log'))};assert len(depths)==3
 single=[c for c in cases if c['quantum']=='1'];labels={1:'allocation_retry',2:'find_zero_word',3:'find_set_word'}
 boundaries=[]
 for phase,header in sorted(phase_headers.items()):
  count=sum(int(c[f'phase{phase}']) for c in single);assert count>0
  boundaries.append(dict(phase=phase,source_loop=labels[phase],header=header,original_loop_depth=depths[header],executed_backedges=count,cases=sum(int(c[f'phase{phase}'])>0 for c in single),raw=str(raw)))
 coverage=[]
 for success,label in ((True,'found_allocation'),(False,'end_beyond_size')):
  selected=[n for n in native if (int(n['result'])<=int(n['size']))==success]
  coverage.append(dict(category=label,cases=len(selected),occurrences=len(selected),output_writes=sum(int(n['writes']) for n in selected),changed_outputs=sum(int(n['writes'])>0 for n in selected),bitmap_word_reads=sum(bitmap_reads[int(n['id'])] for n in selected),crosses_bitmap_word=sum(len(bitmap_words[int(n['id'])])>1 for n in selected),largest_trace=max(int(n['events']) for n in selected),raw=str(raw)))
 for field in ('larger','zero_ties','better_ties','kept_ties','smaller'):
  selected=[n for n in native if int(n[field])];count=sum(int(n[field]) for n in selected);assert count>0
  coverage.append(dict(category=field,cases=len(selected),occurrences=count,output_writes=2*count if field in ('larger','zero_ties','better_ties') else 0,changed_outputs='',bitmap_word_reads='',crosses_bitmap_word='',largest_trace='',raw=str(raw)))
 stem='results/proto-percpu-zero-area-20261012-'
 attempts=[dict(attempt='preflight',native_rc='unrun',compiled_rc='unrun',diagnostic='source without -fms-extensions fails 4 header errors; corrected source compiles',raw=stem+'preflight/'),dict(attempt='01',native_rc='unrun',compiled_rc='unrun',diagnostic='three objects emit; control build fails unused helper under -Werror',raw=stem+'01/'),dict(attempt='02',native_rc=0,compiled_rc=0,diagnostic='2699 native and 5398 compiled comparisons pass; write-before-later-success coverage missing',raw=stem+'02/'),dict(attempt='03',native_rc='unrun',compiled_rc=1,diagnostic='exact positive object reaches -ENOSPC at 16777215 log bytes; no source execution',raw=stem+'03/'),dict(attempt='04',native_rc=0,compiled_rc=0,diagnostic='add success-after-skip inputs; 3035 native and 6070 compiled comparisons pass',raw=str(raw)),dict(attempt='05-extract-early',native_rc='unrun',compiled_rc='unrun',diagnostic='host extract rc1: control.rc not yet unpacked; no CSV written; retained completion reused',raw=str(retry)),dict(attempt='05',native_rc='unrun',compiled_rc=0,diagnostic='same exact positive objects/image load with complete named 64-MiB logs; no source execution',raw=str(retry))]
 for name,data in [('measurements.csv',rows),('boundaries.csv',boundaries),('coverage.csv',coverage),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original-native requests; {len(cases)} compiled comparisons; three executed cuts; {sum(int(c["events"]) for c in cases)} ordered reads/writes; zero errors')
if __name__=='__main__':main()
