#!/usr/bin/env python3
"""Extract the selected folio PTE scan's admission and separate native pairs."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--prior',type=Path);p.add_argument('--retry',type=Path);args=p.parse_args();raw=args.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));cases=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
 assert len(native)==5616 and len(cases)>=11232
 assert all(n['result']==n['traced_result']==n['expected'] and int(n['errors'])==0 and int(n['input_errors'])==0 for n in native)
 assert all(int(v)==0 for c in cases for k,v in c.items() if k.endswith('_errors'))
 for c in cases:
  n=native[int(c['id'])]
  assert all(c[k]==n[k] for k in ('order','offset','start','maximum','pattern','kind','pfn','result','reads'))
  assert c['result']==c['oracle']
 assert list(csv.DictReader(io.StringIO(read('compiled/verdict.csv'))))==[{'cases':str(len(cases)),'errors':'0'}]
 coverage=[]
 for kind in ('0','1','2'):
  selected=[n for n in native if n['kind']==kind]
  coverage.append(dict(pte_kind=kind,cases=len(selected),reads=sum(int(n['reads']) for n in selected),folio_clipped=sum((1<<int(n['order']))-int(n['offset'])<int(n['maximum']) for n in selected),full_extent=sum(int(n['result'])==min(int(n['maximum']),(1<<int(n['order']))-int(n['offset'])) for n in selected),mismatch=sum(int(n['result'])<min(int(n['maximum']),(1<<int(n['order']))-int(n['offset'])) for n in selected),page_limit=sum(int(n['maximum'])==512-int(n['start']) for n in selected),largest_result=max(int(n['result']) for n in selected),raw=str(raw)))
 for line in read('native/oracle.txt').splitlines():
  words=list(map(int,line.split()));identity,result,count=words[:3];trace=[words[i:i+3] for i in range(3,len(words),3)];n=native[identity]
  assert len(trace)==count and result==int(n['result'])
  assert trace[0][0]==2**64-1 and trace[0][1]==776
  ptes=[event for event in trace if event[0]>=4096 and event[0]<8192]
  extent=min(int(n['maximum']),(1<<int(n['order']))-int(n['offset']))
  assert len(ptes)==result-1+(result<extent)
  assert all(event[0]==4096+8*(int(n['start'])+i+1) and event[1]==8 for i,event in enumerate(ptes))
  assert count==3+len(ptes)  # vmemmap, folio flags, order, then PTE reads
 rows=[]
 retried={}
 if args.retry:
  def retry(name):return gzip.decompress((args.retry/(name+'.gz')).read_bytes()).decode()
  assert retry('compiled/control.rc').strip()=='0'
  for q in (0,512):assert gzip.decompress((raw/f'{q}.o.gz').read_bytes())==gzip.decompress((args.retry/f'{q}.o.gz').read_bytes())
  assert json.loads(read('compiled-command.json'))['image_sha256']==json.loads(retry('compiled-command.json'))['image_sha256']
  retried={int(a['quantum']):a for a in csv.DictReader(io.StringIO(retry('compiled/admission.csv')))}
 for a in csv.DictReader(io.StringIO(read('compiled/admission.csv'))):
  q=int(a['quantum']);initial_rc=a['rc'];initial_log=read(f'compiled/{q}-verifier.log');log=initial_log;evidence=str(raw)
  if q in retried:a=retried[q];log=retry(f'compiled/{q}-verifier.log');evidence=str(args.retry)
  matches=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
  work,limit,maximum,total,peak=map(int,matches[-1]);assert limit==1000000
  lines=read(f'shape-{q}.log').splitlines();label=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values')
  slots,record,source_loops,remaining_loops,cuts,spills=map(int,lines[label+1].split(','))
  selected=[c for c in cases if int(c['quantum'])==q];independent=int("('lookup_step') is safe for any args" in log)
  if q in (1,16):assert int(a['rc'])==0 and independent and source_loops==1 and remaining_loops==0 and cuts==1
  elif q==512:
   if int(a['rc'])==0:assert "('lookup_bounded') is safe for any args" in log
   else:assert 'infinite loop' in log or 'too complex' in log or 'program is too large' in log
  else:assert int(a['rc'])!=0 and ('infinite loop' in log or 'too complex' in log)
  if q==16:assert f"('parser_group_{q}') is safe for any args" in log
  rows.append(dict(quantum=q,form={0:'unrestricted_loop',512:'page_bound_loop',1:'returning_step',16:'returning_group'}[q],calls_per_entry=16 if q==16 else 1,load_rc=a['rc'],initial_load_rc=initial_rc,initial_log_bytes=len(initial_log.encode()),compact_retry=int(q in retried),instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=record,spills=spills,source_loops=source_loops,remaining_loops=remaining_loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(f"('parser_group_{q}') is safe for any args" in log),cases=len(selected),pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),reads=sum(int(c['reads']) for c in selected),maximum_reads=max([int(c['reads']) for c in selected] or [0]),errors=0,rejection=next((line.strip() for line in log.splitlines() if 'infinite loop' in line or 'too complex' in line or 'program is too large' in line),'') if int(a['rc']) else '',raw=evidence))
 attempts=[]
 if args.prior:
  def prior(name):return gzip.decompress((args.prior/(name+'.gz')).read_bytes()).decode()
  assert prior('native/control.rc').strip()=='0' and prior('compiled/control.rc').strip()=='4'
  failures=list(csv.DictReader(io.StringIO(prior('compiled/admission.csv'))));assert len(failures)==3 and all(n['rc']=='-22' for n in failures)
  for q in (0,512,1):assert 'R1 is not a scalar' in prior(f'compiled/{q}-verifier.log')
  attempts.append(dict(attempt=1,host_shape_rc=0,host_control_rc=0,native_rc=0,compiled_rc=4,diagnostic='diagnostic passes map address to scalar observer; all three loads stop before loop verification, no compiled execution',raw=str(args.prior)))
 attempts.append(dict(attempt=len(attempts)+1,host_shape_rc=json.loads(read('shape-build.log').splitlines()[0])['rc'],host_control_rc=json.loads(read('control-build.log').splitlines()[0])['rc'],native_rc=read('native/control.rc').strip(),compiled_rc=read('compiled/control.rc').strip(),diagnostic='global scalar loaded directly before logging; page-bound and returning-step outcomes recorded separately',raw=str(raw)))
 if args.retry:attempts.append(dict(attempt=len(attempts)+1,host_shape_rc='unrun',host_control_rc=json.loads(retry('control-build.log').splitlines()[0])['rc'],native_rc='unrun',compiled_rc=retry('compiled/control.rc').strip(),diagnostic='same exact negative objects and image; log level 4 replaces saturated level 2; E2BIG budgets confirmed; no source execution',raw=str(args.retry)))
 for name,data in [('measurements.csv',rows),('coverage.csv',coverage),('cases.csv',[{k:c[k] for k in ('quantum','id','result','oracle','reads','calls','pending','trace_errors','input_errors','result_errors','read_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors')} for c in cases]),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print('5,616 original-native requests; admitted compiled forms preserve every count and ordered read')
if __name__=='__main__':main()
