#!/usr/bin/env python3
"""Extract the selected Linux list/string lookup's admission and separate native pairs."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--prior',type=Path);args=p.parse_args();raw=args.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));cases=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
 assert len(native)==888 and len(cases)==1776
 assert all(n['result']==n['traced_result']==n['expected'] and int(n['errors'])==0 and int(n['input_errors'])==0 for n in native)
 assert all(int(v)==0 for c in cases for k,v in c.items() if k.endswith('_errors'))
 for c in cases:
  n=native[int(c['id'])]
  assert all(c[k]==n[k] for k in ('nodes','length','mode','alphabet','result','reads'))
  assert c['result']==c['oracle']
 assert list(csv.DictReader(io.StringIO(read('compiled/verdict.csv'))))==[{'cases':'1776','errors':'0'}]
 assert all(sum(int(c[k]) for c in cases if c['quantum']=='1')>0 for k in ('list_pending','string_pending'))
 rows=[]
 for a in csv.DictReader(io.StringIO(read('compiled/admission.csv'))):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log')
  matches=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
  work,limit,maximum,total,peak=map(int,matches[-1]);assert limit==1000000
  lines=read(f'shape-{q}.log').splitlines();label=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values')
  slots,record,source_loops,remaining_loops,cuts,spills=map(int,lines[label+1].split(','))
  selected=[c for c in cases if int(c['quantum'])==q];independent=int("('lookup_step') is safe for any args" in log)
  if q:assert int(a['rc'])==0 and independent and source_loops==2 and remaining_loops==0 and cuts==2
  else:assert int(a['rc'])!=0 and ('infinite loop' in log or 'too complex' in log)
  if q>1:assert f"('parser_group_{q}') is safe for any args" in log
  rows.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=record,spills=spills,source_loops=source_loops,remaining_loops=remaining_loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(f"('parser_group_{q}') is safe for any args" in log),cases=len(selected),pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),reads=sum(int(c['reads']) for c in selected),maximum_reads=max([int(c['reads']) for c in selected] or [0]),list_pending=sum(int(c['list_pending']) for c in selected),string_pending=sum(int(c['string_pending']) for c in selected),errors=0,rejection=next((line.strip() for line in log.splitlines() if 'infinite loop' in line or 'too complex' in line),'') if not q else '',raw=str(raw)))
 attempts=[]
 if args.prior:
  def prior(name):return gzip.decompress((args.prior/(name+'.gz')).read_bytes()).decode()
  failed=list(csv.DictReader(io.StringIO(prior('native/cases.csv'))))
  assert len(failed)==888 and all(n['result']==n['traced_result']==n['expected'] and n['input_errors']=='0' for n in failed)
  assert prior('native/control.rc').strip()=='3' and sum(int(n['errors']) for n in failed)==9
  assert not (args.prior/'compiled/control.rc.gz').exists()
  attempts.append(dict(attempt=1,host_shape_rc=json.loads(prior('shape-build.log').splitlines()[0])['rc'],native_rc=3,compiled_rc='unrun',diagnostic='all 888 native results match; nine traces exceed 16384 events, maximum 16707; diagnostic buffers enlarged',raw=str(args.prior)))
 attempts.append(dict(attempt=len(attempts)+1,host_shape_rc=json.loads(read('shape-build.log').splitlines()[0])['rc'],native_rc=read('native/control.rc').strip(),compiled_rc=read('compiled/control.rc').strip(),diagnostic='actual strcmp closure retained; both source cuts execute; expected unsplit refusal retained',raw=str(raw)))
 for name,data in [('measurements.csv',rows),('cases.csv',[{k:c[k] for k in ('quantum','id','result','oracle','reads','calls','pending','trace_errors','input_errors','result_errors','read_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors','list_pending','string_pending')} for c in cases]),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print('888 original-native / 1,776 JIT comparisons; all first-object identities and ordered reads match')
if __name__=='__main__':main()
