#!/usr/bin/env python3
"""Extract the selected perf-group successor's admission and separate native pairs."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--prior',type=Path);args=p.parse_args();raw=args.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));cases=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
 assert len(native)==2187 and len(cases)==4374
 assert all(n['result']==n['traced_result']==n['expected'] and int(n['errors'])==0 and int(n['input_errors'])==0 for n in native)
 assert all(int(v)==0 for c in cases for k,v in c.items() if k.endswith('_errors'))
 for c in cases:
  n=native[int(c['id'])]
  assert all(c[k]==n[k] for k in ('nodes','profile','repeat','placement','position','red_leaves','unlinked','pmu','result','reads'))
  assert c['result']==c['oracle']
 assert list(csv.DictReader(io.StringIO(read('compiled/verdict.csv'))))==[{'cases':'4374','errors':'0'}]
 coverage={kind:dict(exit=kind,cases=0,matches=0,reads=0,pmu_context_reads=0,raw=str(raw)) for kind in ('unlinked','exhausted','cpu_boundary','pmu_boundary','wildcard_match','explicit_match')}
 for line in read('native/oracle.txt').splitlines():
  words=list(map(int,line.split()));identity,result,count=words[:3];trace=[words[i:i+3] for i in range(3,len(words),3)]
  assert len(trace)==count and result==int(native[identity]['result'])
  cpu=[event for event in trace if event[1]==4]
  # Measured fixture: events start at 16 with stride 1304; contexts follow
  # 255 event slots. CPU width is 4; the event context pointer is at byte 584.
  contexts=sum(16<=event[0]<16+1304*255 and (event[0]-16)%1304==584 for event in trace)
  if native[identity]['unlinked']=='1':
   kind='unlinked';assert count==1 and not result and trace[0][1]==520 and trace[0][0]==trace[0][2]
  elif not cpu:kind='exhausted';assert not result and not contexts
  else:
   assert len(cpu)==2
   if cpu[0][2]!=cpu[1][2]:kind='cpu_boundary';assert not result and not contexts
   elif native[identity]['pmu']=='-1':kind='wildcard_match';assert result and not contexts
   else:
    kind='explicit_match' if result else 'pmu_boundary';assert contexts==1
    assert trace[-1][1]==264 and 16+(1304*255)<=trace[-1][0]<16+(1304+112)*255
  if native[identity]['pmu']=='-1':assert contexts==0
  row=coverage[kind];row['cases']+=1;row['matches']+=bool(result);row['reads']+=count;row['pmu_context_reads']+=contexts
 assert all(row['cases'] for row in coverage.values())
 assert all(sum(int(c[k]) for c in cases if c['quantum']=='1')>0 for k in ('descent_pending','parent_pending'))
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
  rows.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=record,spills=spills,source_loops=source_loops,remaining_loops=remaining_loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(f"('parser_group_{q}') is safe for any args" in log),cases=len(selected),pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),reads=sum(int(c['reads']) for c in selected),maximum_reads=max([int(c['reads']) for c in selected] or [0]),descent_pending=sum(int(c['descent_pending']) for c in selected),parent_pending=sum(int(c['parent_pending']) for c in selected),errors=0,rejection=next((line.strip() for line in log.splitlines() if 'infinite loop' in line or 'too complex' in line),'') if not q else '',raw=str(raw)))
 attempts=[]
 if args.prior:
  def prior(name):return gzip.decompress((args.prior/(name+'.gz')).read_bytes()).decode()
  host=json.loads(prior('control-build.log').splitlines()[0]);assert host['rc']==1
  assert "more '%' conversions than data arguments" in prior('control-build.log')
  assert not (args.prior/'native/control.rc.gz').exists()
  attempts.append(dict(attempt=1,host_shape_rc=json.loads(prior('shape-build.log').splitlines()[0])['rc'],host_control_rc=1,native_rc='unrun',compiled_rc='unrun',diagnostic='extra CSV format field rejected by -Werror before either guest; corrected',raw=str(args.prior)))
 attempts.append(dict(attempt=len(attempts)+1,host_shape_rc=json.loads(read('shape-build.log').splitlines()[0])['rc'],host_control_rc=json.loads(read('control-build.log').splitlines()[0])['rc'],native_rc=read('native/control.rc').strip(),compiled_rc=read('compiled/control.rc').strip(),diagnostic='both successor loops, unlinked guard and CPU/PMU boundaries retained; expected unsplit refusal',raw=str(raw)))
 for name,data in [('measurements.csv',rows),('coverage.csv',list(coverage.values())),('cases.csv',[{k:c[k] for k in ('quantum','id','result','oracle','reads','calls','pending','trace_errors','input_errors','result_errors','read_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors','descent_pending','parent_pending')} for c in cases]),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print('2,187 original-native / 4,374 JIT comparisons; all next-event identities and ordered reads match')
if __name__=='__main__':main()
