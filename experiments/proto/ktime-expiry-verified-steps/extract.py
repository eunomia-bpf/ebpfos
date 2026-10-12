#!/usr/bin/env python3
"""Extract named verification, output timing, scheduled reads and stable originals."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
SENTINEL=0xa55a1234deadcafe

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--retry',type=Path,required=True);a=p.parse_args();raw,retry=a.raw,a.retry
 def read(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 def table(root,name):return list(csv.DictReader(io.StringIO(read(root,name))))
 assert all(read(raw,m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 assert read(retry,'compiled/control.rc').strip()=='0'
 native=table(raw,'native/cases.csv');cases=table(raw,'compiled/cases.csv');assert len(native)==420 and len(cases)==840
 for n in native:
  assert n['errors']=='0' and n['valid']==n['final_valid'] and n['output']==n['final_output']
  mode,odd,tries=int(n['mode']),int(n['odd_reads']),int(n['retries'])
  assert int(n['valid'])==int(mode==0)
  assert int(n['attempts'])==(0 if mode==1 else tries+1)
  assert int(n['validations'])==(0 if mode==1 else tries+(mode==0))
  if mode:assert int(n['output'])==SENTINEL
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors') or k=='pending_writes')
  n=native[int(c['id'])];assert (c['valid'],c['output'],c['events'])==(n['valid'],n['output'],n['events'])
  q=int(c['quantum']);assert q in (1,16)
  outer=int(n['retries'])*(n['mode']!='1');inner=int(n['attempts'])*max(0,int(n['odd_reads'])-1)
  assert int(c['pending'])==(outer+inner)//q and int(c['calls'])==int(c['pending'])+3
  assert int(c['phase1'])+int(c['phase2'])==int(c['pending'])
  if q==1:assert int(c['phase1'])==outer and int(c['phase2'])==inner
 assert table(raw,'compiled/verdict.csv')==[{'cases':'840','errors':'0'}]
 # Reconstruct locations/values from the declared schedule, independent of
 # generated loop phases. Stable originals are checked separately in C++.
 reads=writes=0
 for line in read(raw,'native/oracle.txt').splitlines():
  values=list(map(int,line.split()));identity,valid,out,count=values[:4];n=native[identity]
  assert len(values)==4+256+16+count*3
  data=values[4:260];control=values[260:276];trace=[values[i:i+3] for i in range(276,len(values),3)]
  assert count==int(n['events']) and valid==int(n['valid']) and out==int(n['output'])
  mode,odd,tries=int(n['mode']),int(n['odd_reads']),int(n['retries'])
  expected=[[256,8,8 if mode==1 else 7]]
  if mode!=1:
   for attempt in range(1,tries+2):
    even=(0xfffffffc+2*(attempt-1))&0xffffffff
    expected.extend([64,8,even|1 if poll<=odd else even] for poll in range(1,odd+2))
    expected.append([256,8,8 if mode==2 and attempt>tries else 7])
    if mode==2 and attempt>tries:break
    step=attempt-1
    cycle=control[0]+100*step;cycle&=(1<<64)-1
    expected.extend([[88,16,cycle],[112,16,1000000000+17*step],[104,16,1234+3*step],[100,8,4],[260,8,int(n['mult'])],[264,8,int(n['shift'])],[272,16,int(n['maxns'])],[64,8,(even+(2 if attempt<=tries else 0))&0xffffffff]])
   if not mode:expected.append([65536,272,out])
  assert trace==expected
  assert sum(bool(flags&256) for address,flags,value in trace)==valid
  reads+=sum(not bool(flags&256) for address,flags,value in trace);writes+=valid
 assert (reads,writes)==(10110,380)
 originals={int(r['quantum']):r for r in table(raw,'compiled/admission.csv')};named={int(r['quantum']):r for r in table(retry,'compiled/admission.csv')}
 assert set(originals)=={0,1,16} and set(named)=={1,16}
 assert json.loads(read(raw,'compiled-command.json'))['image_sha256']==json.loads(read(retry,'compiled-command.json'))['image_sha256']
 def stats(s):
  m=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',s);assert m
  v=tuple(map(int,m[-1]));assert v[1]==1000000;return v
 measured=[]
 for q,x in originals.items():
  log=read(raw,f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=stats(log);evidence=str(raw)
  if q:
   assert gzip.decompress((raw/f'{q}.o.gz').read_bytes())==gzip.decompress((retry/f'{q}.o.gz').read_bytes())
   full=read(retry,f'compiled/{q}-verifier.log');assert stats(full)==stats(log)
   assert "('expiry_step') is safe for any args" in full
   if q==16:assert "('parser_group_16') is safe for any args" in full
   assert named[q]['rc']==x['rc']=='0' and named[q]['instructions']==x['instructions'] and named[q]['jit_bytes']==x['jit_bytes']
   log=full;evidence=str(retry)
  else:assert x['rc']=='-22' and 'infinite loop detected at insn 30' in log
  lines=read(raw,f'shape-{q}.log').splitlines();i=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[i+1].split(','))
  assert loops==2 and (remaining,cuts)==((0,2) if q else (2,0))
  assert int(x['record_slots'])==slots+1 and record==slots*8
  if q:assert (slots,spills)==(27,21) and 'phase,1,.preheader1' in lines and 'phase,2,.preheader' in lines
  expected_layout=[('',256,4),('.preheader1',64,4),('.preheader',64,4),('.loopexit',256,4),('',88,8),('',112,8),('',104,8),('',100,4),('',260,4),('',264,4),('',272,8),('',64,4)]
  start=lines.index('source_read,offset,width');got=[]
  for row in lines[start+1:i]:
   bb,offset,width=row.split(',');got.append((bb,int(offset),int(width)))
  assert got==expected_layout and 'clock_input,640' in lines
  selected=[c for c in cases if int(c['quantum'])==q]
  measured.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=(slots+1)*8,cut_record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q!=0),independently_verified_group=int(q==16),schedule_cases=len(selected),source_events=sum(int(c['events']) for c in selected),source_reads=reads if q else 0,source_writes=writes if q else 0,pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),pending_output_writes=0,errors=0,log_bytes=len(log.encode()),raw=evidence,execution_raw=str(raw) if q else 'unrun'))
 single=[c for c in cases if c['quantum']=='1']
 boundaries=[dict(phase=i,source_loop=label,header=header,executed_backedges=sum(int(c[f'phase{i}']) for c in single),cases=sum(int(c[f'phase{i}'])>0 for c in single),pending_output_writes=0,raw=str(raw)) for i,label,header in ((1,'sequence_validation_retry','.preheader1'),(2,'odd_sequence_wait','.preheader'))]
 coverage=[]
 groups=[('successful_conversion',lambda n:n['mode']=='0'),('early_clock_id_mismatch',lambda n:n['mode']=='1'),('clock_id_changes_inside_retry',lambda n:n['mode']=='2'),('odd_sequence_backedge',lambda n:int(n['odd_reads'])>1 and n['mode']!='1'),('failed_sequence_validation',lambda n:int(n['retries'])>0 and n['mode']!='1'),('expired_stable_input',lambda n:int(n['expiry'])<1000000077),('positive_delta_cap_zero',lambda n:n['maxns']=='0' and int(n['expiry'])>1000000077),('large_conversion_shift',lambda n:n['shift']=='63')]
 for label,predicate in groups:
  sel=[n for n in native if predicate(n)];assert sel
  coverage.append(dict(category=label,schedule_cases=len(sel),original_stable_calls=len(sel)*2,valid=sum(int(n['valid']) for n in sel),events=sum(int(n['events']) for n in sel),output_unchanged=sum(int(n['output'])==SENTINEL for n in sel),initial_final_differences=sum((n['initial_valid'],n['initial_output'])!=(n['final_valid'],n['final_output']) for n in sel),raw=str(raw)))
 attempts=[dict(attempt='preflight',native_rc='unrun',compiled_rc='unrun',diagnostic='one canonical recursive extraction and native layout shaping; no guest',raw='results/proto-ktime-expiry-20261012-preflight'),dict(attempt='01',native_rc='unrun',compiled_rc='unrun',diagnostic='host shape abort: observer includes wrapper argument loads; Unknown source global read; no guest',raw='results/proto-ktime-expiry-20261012-01'),dict(attempt='02',native_rc=0,compiled_rc=0,diagnostic='observe source before wrapping; 840 stable original calls and 840 scheduled compiled comparisons pass',raw=str(raw)),dict(attempt='03',native_rc='unrun',compiled_rc=0,diagnostic='same positive objects/image; complete named loads only; no source execution',raw=str(retry))]
 layout=[dict(field=name,fixture_offset=offset,width=width,raw=str(raw)) for name,offset,width in [('sequence',64,4),('clock_id',256,4),('base_cycles',88,8),('base_ns',112,8),('xtime_nsec',104,8),('read_shift',100,4),('conversion_mult',260,4),('conversion_shift',264,4),('maximum_ns',272,8)]]
 for name,rows in [('measurements.csv',measured),('boundaries.csv',boundaries),('coverage.csv',coverage),('native.csv',native),('cases.csv',cases),('attempts.csv',attempts),('layout.csv',layout)]:
  with (HERE/name).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 print('840 stable original calls; 840 scheduled compiled comparisons; 20220 reads/760 writes; no pending writes; zero errors')
if __name__=='__main__':main()
