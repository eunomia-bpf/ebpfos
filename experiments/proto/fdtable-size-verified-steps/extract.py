#!/usr/bin/env python3
"""Extract two source backedges, named admission and complete native comparisons."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--retry',type=Path,required=True);p.add_argument('--failed',type=Path,required=True);a=p.parse_args();raw,retry,failed=a.raw,a.retry,a.failed
 def read(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 def table(root,name):return list(csv.DictReader(io.StringIO(read(root,name))))
 assert all(read(raw,m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 assert read(retry,'compiled/control.rc').strip()=='0'
 assert read(failed,'native/control.rc').strip()=='134' and not (failed/'compiled/control.rc.gz').exists()
 assert 'INPUT_WORDS 2080' in read(failed,'fixture.h') and 'INPUT_WORDS 2096' in read(raw,'fixture.h')
 native=table(raw,'native/cases.csv');cases=table(raw,'compiled/cases.csv')
 assert len(native)==1442 and len(cases)==2884
 for n in native:
  assert n['result']==n['traced']==n['expected'] and n['errors']==n['input_errors']=='0'
  assert int(n['result'])>=64 and int(n['result'])%64==0
  if n['reason'] in ('0','1'):assert n['result']=='64'
  if n['reason']=='0':assert n['first']==n['size'] and n['second']=='4294967295'
  if n['reason']=='3':assert n['second']=='4294967295'
  if n['reason']=='2':assert int(n['second'])<int(n['from']) and int(n['result'])==int(n['second'])//64*64+64
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];q=int(c['quantum']);assert q in (1,16)
  assert c['events']==n['events'] and c['result']==c['oracle']==n['result']
  back=int(n['back1'])+int(n['back2']);assert int(c['pending'])==back//q
  assert int(c['calls'])==int(c['pending'])+3
  assert sum(int(c[f'phase{i}']) for i in range(1,9))==int(c['pending'])
  assert all(c[f'phase{i}']=='0' for i in range(3,9))
  if q==1:assert c['phase1']==n['back1'] and c['phase2']==n['back2']
 assert table(raw,'compiled/verdict.csv')==[{'cases':'2884','admitted':'2','errors':'0'}]
 # Independently check every observed read location, both scan lengths and
 # the conditional endpoint reads. Native traces remain the differential oracle.
 for line in read(raw,'native/oracle.txt').splitlines():
  words=list(map(int,line.split()));identity,result,count=words[:3];n=native[identity]
  trace=[words[i:i+3] for i in range(3,len(words),3)];assert len(trace)==count==int(n['events']) and result==int(n['result'])
  size,first,hole,start,to=map(lambda k:int(n[k]),('size','first','hole','from','to'))
  first_words=[]
  if size:
   stop=0 if first==size else first//64
   first_words=[128+8*w for w in range((size-1)//64,stop-1,-1)]
  expected=[(address,16) for address in first_words]
  if first!=size and hole:
   expected.append((68,8))
   if to>=first:
    expected.append((64,8))
    if start<=first and start:
     second=int(n['second']);stop=0 if second==start else second//64
     expected.extend((128+8*w,16) for w in range((start-1)//64,stop-1,-1))
  assert [(addr,flags) for addr,flags,value in trace]==expected
  assert all((flags==16 and 128<=addr<8320 and not addr%8) or (flags==8 and addr in (64,68)) for addr,flags,value in trace)
  assert all(0<=value<(1<<64) and (flags!=8 or value<(1<<32)) for addr,flags,value in trace)
 original={int(x['quantum']):x for x in table(raw,'compiled/admission.csv')};named={int(x['quantum']):x for x in table(retry,'compiled/admission.csv')}
 assert set(original)=={0,1,16} and set(named)=={1,16}
 assert json.loads(read(raw,'compiled-command.json'))['image_sha256']==json.loads(read(retry,'compiled-command.json'))['image_sha256']
 def stats(log):
  matches=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
  assert matches;result=tuple(map(int,matches[-1]));assert result[1]==1000000;return result
 rows=[];phase_headers={}
 for q,x in original.items():
  log=read(raw,f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=stats(log);evidence=str(raw);independent=0
  if q:
   assert gzip.decompress((raw/f'{q}.o.gz').read_bytes())==gzip.decompress((retry/f'{q}.o.gz').read_bytes())
   full=read(retry,f'compiled/{q}-verifier.log');assert stats(full)==stats(log)
   assert named[q]['rc']==x['rc']=='0' and named[q]['instructions']==x['instructions'] and named[q]['jit_bytes']==x['jit_bytes']
   assert "('fdtable_step') is safe for any args" in full
   if q==16:assert "('parser_group_16') is safe for any args" in full
   independent=1;evidence=str(retry);log=full
  else:assert x['rc']=='-7' and 'BPF program is too large. Processed 1000001 insn' in log and work==1000001
  lines=read(raw,f'shape-{q}.log').splitlines();assert 'inlined_calls,2' in lines and 'promoted_locals,0' in lines
  i=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[i+1].split(','))
  assert loops==2 and (remaining,cuts)==((0,2) if q else (2,0)) and record==slots*8
  headers={int(n):name for n,name in re.findall(r'^phase,(\d+),(.+)$','\n'.join(lines),re.M)}
  if q:
   assert headers=={1:'_find_last_bit.bb.2.i2',2:'_find_last_bit.bb.2.i'} and record==272 and spills==28
   phase_headers=headers
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(1442 if q else 0)
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),writes=0,calls=sum(int(c['calls']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection='BPF program is too large. Processed 1000001 insn' if not q else '',log_bytes=len(log.encode()),raw=evidence,execution_raw=str(raw) if q else 'unrun'))
 single=[c for c in cases if c['quantum']=='1']
 boundaries=[dict(phase=i,source_loop=label,header=phase_headers[i],executed_backedges=sum(int(c[f'phase{i}']) for c in single),cases=sum(int(c[f'phase{i}'])>0 for c in single),raw=str(raw)) for i,label in ((1,'first_descending_search'),(2,'search_below_removed_range'))]
 assert all(int(r['executed_backedges'])>0 for r in boundaries)
 coverage=[]
 groups=[(label,lambda n,r=r:int(n['reason'])==r) for r,label in enumerate(('empty_first_search','range_removes_all','second_search_has_answer','range_absent_or_ignored'))]
 groups.extend([('partial_word',lambda n:int(n['size'])%64!=0),('out_of_range_bits',lambda n:n['kind']=='0' and n['pattern'] in ('4','5')),('full_fixture_size',lambda n:n['size']=='65536'),('second_search_backedge',lambda n:int(n['back2'])>0)])
 for label,predicate in groups:
  selected=[n for n in native if predicate(n)];assert selected
  coverage.append(dict(category=label,cases=len(selected),events=sum(int(n['events']) for n in selected),first_backedges=sum(int(n['back1']) for n in selected),second_backedges=sum(int(n['back2']) for n in selected),maximum_events=max(int(n['events']) for n in selected),maximum_result=max(int(n['result']) for n in selected),raw=str(raw)))
 attempts=[dict(attempt='01',native_rc=134,compiled_rc='unrun',diagnostic='fixture extent assertion aborts native setup for out-of-range stored tail bits; incomplete output; no compiled guest',raw=str(failed)),dict(attempt='02',native_rc=0,compiled_rc=0,diagnostic='larger fixture; 1442 original/clone/model and 2884 compiled comparisons; both source edges checked',raw=str(raw)),dict(attempt='03',native_rc='unrun',compiled_rc=0,diagnostic='exact positive objects/image; complete named loads only; no source execution',raw=str(retry))]
 for name,data in [('measurements.csv',rows),('boundaries.csv',boundaries),('coverage.csv',coverage),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} native requests; {len(cases)} compiled comparisons; {sum(int(c["events"]) for c in cases)} reads; both edges executed; zero errors')
if __name__=='__main__':main()
