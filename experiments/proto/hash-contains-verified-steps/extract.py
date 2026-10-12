#!/usr/bin/env python3
"""Extract the selected pair of ftrace bucket walks's stock loads and native pairs."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));cases=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
 assert len(native)==2364 and len(cases)==4728
 assert all(n['result']==n['traced_result']==n['expected'] and int(n['errors'])==0 and int(n['input_errors'])==0 for n in native)
 assert all(int(v)==0 for c in cases for k,v in c.items() if k.endswith('_errors'))
 for c in cases:
  n=native[int(c['id'])]
  assert all(c[k]==n[k] for k in ('bits','query','filter_nodes','filter_mode','filter_count','filter_flags','filter_null','notrace_nodes','notrace_mode','notrace_count','notrace_flags','notrace_null','alias','result','reads'))
  assert c['result']==c['oracle']
 assert all(int(c['pending'])==int(c['phase1_pending'])+int(c['phase2_pending']) for c in cases)
 assert list(csv.DictReader(io.StringIO(read('compiled/verdict.csv'))))==[{'cases':'4728','errors':'0'}]
 rows=[]
 for a in csv.DictReader(io.StringIO(read('compiled/admission.csv'))):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log')
  matches=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
  work,limit,maximum,total,peak=map(int,matches[-1]);assert limit==1000000
  lines=read(f'shape-{q}.log').splitlines();label=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values')
  slots,record,source_loops,remaining_loops,cuts,spills=map(int,lines[label+1].split(','))
  selected=[c for c in cases if int(c['quantum'])==q];independent=int("('contains_step') is safe for any args" in log)
  if q:assert int(a['rc'])==0 and independent
  else:assert int(a['rc'])!=0 and 'infinite loop detected' in log
  rows.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=record,spills=spills,source_loops=source_loops,remaining_loops=remaining_loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(f"('parser_group_{q}') is safe for any args" in log),cases=len(selected),pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),phase1_pending=sum(int(c['phase1_pending']) for c in selected),phase2_pending=sum(int(c['phase2_pending']) for c in selected),reads=sum(int(c['reads']) for c in selected),maximum_reads=max([int(c['reads']) for c in selected] or [0]),errors=0,rejection=next((line for line in log.splitlines() if 'infinite loop detected' in line),''),raw=str(raw)))
 attempt=dict(attempt=1,host_shape_rc=json.loads(read('shape-build.log').splitlines()[0])['rc'],native_rc=read('native/control.rc').strip(),compiled_rc=read('compiled/control.rc').strip(),diagnostic='first build and both KVM guests pass; expected unsplit refusal retained',raw=str(raw))
 for name,data in [('measurements.csv',rows),('cases.csv',cases),('native.csv',native),('attempts.csv',[attempt])]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print('2364 original-native / 4728 JIT comparisons; complete Boolean results and ordered reads match')
if __name__=='__main__':main()
