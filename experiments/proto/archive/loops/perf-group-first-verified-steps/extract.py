#!/usr/bin/env python3
"""Extract the selected perf-group search's admission and separate native pairs."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);args=p.parse_args();raw=args.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));cases=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
 assert len(native)==1766 and len(cases)==3532
 assert all(n['result']==n['traced_result']==n['expected'] and int(n['errors'])==0 and int(n['input_errors'])==0 for n in native)
 assert all(int(v)==0 for c in cases for k,v in c.items() if k.endswith('_errors'))
 for c in cases:
  n=native[int(c['id'])]
  assert all(c[k]==n[k] for k in ('nodes','profile','repeat','placement','cpu','pmu','result','reads'))
  assert c['result']==c['oracle']
 assert list(csv.DictReader(io.StringIO(read('compiled/verdict.csv'))))==[{'cases':'3532','errors':'0'}]
 coverage={kind:dict(query=kind,cases=0,matches=0,misses=0,source_cpu_reads=0,pmu_context_reads=0,saved_answer_cases=0,raw=str(raw)) for kind in ('wildcard','explicit')}
 for line in read('native/oracle.txt').splitlines():
  words=list(map(int,line.split()));identity,result,count=words[:3];trace=[words[i:i+3] for i in range(3,len(words),3)]
  assert len(trace)==count and result==int(native[identity]['result'])
  row=coverage['wildcard' if native[identity]['pmu']=='-1' else 'explicit']
  cpu=[event for event in trace if event[1]==4]
  # Measured fixture layout: event region starts at 16, stride 1304,
  # CPU at 668 and PMU-context pointer at 584; 255 available event slots.
  contexts=sum(16<=event[0]<16+1304*255 and (event[0]-16)%1304==584 for event in trace)
  if row['query']=='wildcard':assert contexts==0
  row['cases']+=1;row['matches']+=bool(result);row['misses']+=not result
  row['source_cpu_reads']+=len(cpu);row['pmu_context_reads']+=contexts
  row['saved_answer_cases']+=bool(result and result!=cpu[-1][0]-668)
 rows=[]
 for a in csv.DictReader(io.StringIO(read('compiled/admission.csv'))):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log')
  matches=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
  work,limit,maximum,total,peak=map(int,matches[-1]);assert limit==1000000
  lines=read(f'shape-{q}.log').splitlines();label=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values')
  slots,record,source_loops,remaining_loops,cuts,spills=map(int,lines[label+1].split(','))
  selected=[c for c in cases if int(c['quantum'])==q];independent=int("('lookup_step') is safe for any args" in log)
  if q:assert int(a['rc'])==0 and independent and source_loops==1 and remaining_loops==0 and cuts==1
  else:assert int(a['rc'])!=0 and ('infinite loop' in log or 'too complex' in log)
  if q>1:assert f"('parser_group_{q}') is safe for any args" in log
  rows.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=record,spills=spills,source_loops=source_loops,remaining_loops=remaining_loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(f"('parser_group_{q}') is safe for any args" in log),cases=len(selected),pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),reads=sum(int(c['reads']) for c in selected),maximum_reads=max([int(c['reads']) for c in selected] or [0]),errors=0,rejection=next((line.strip() for line in log.splitlines() if 'infinite loop' in line or 'too complex' in line),'') if not q else '',raw=str(raw)))
 attempt=dict(attempt=1,host_shape_rc=json.loads(read('shape-build.log').splitlines()[0])['rc'],native_rc=read('native/control.rc').strip(),compiled_rc=read('compiled/control.rc').strip(),diagnostic='actual optimized root/CPU/PMU signature; signed CPU and wildcard PMU tested; expected unsplit refusal retained',raw=str(raw))
 attempts=[attempt]
 for name,data in [('measurements.csv',rows),('coverage.csv',list(coverage.values())),('cases.csv',[{k:c[k] for k in ('quantum','id','result','oracle','reads','calls','pending','trace_errors','input_errors','result_errors','read_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors')} for c in cases]),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print('1,766 original-native / 3,532 JIT comparisons; all first-event identities and ordered reads match')
if __name__=='__main__':main()
