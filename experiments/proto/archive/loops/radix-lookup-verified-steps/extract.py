#!/usr/bin/env python3
"""Extract actual radix loop cuts, output publication and separate-native pairs."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name,root=raw):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));cases=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
 assert len(native)==320 and len(cases)==640
 assert all(n['result']==n['stable_result'] and n['node']==n['stable_node'] and n['slot']==n['stable_slot'] and int(n['errors'])==int(n['stable_input_errors'])==0 for n in native)
 assert all(int(v)==0 for c in cases for k,v in c.items() if k.endswith('_errors'))
 for c in cases:
  n=native[int(c['id'])];assert all(c[k]==n[k] for k in ('depth','retries','kind','index','result','node','slot','events','publications'))
 event_counts={}
 for line in read('native/oracle.txt').splitlines():
  values=list(map(int,line.split()));start=6+1588;events=values[4];assert len(values)==start+events*3
  writes=[i for i in range(events) if values[start+i*3+1]==0x111]
  assert writes==[] or writes==[events-2,events-1]
  if writes:assert [values[start+i*3] for i in writes]==[0,1]
  event_counts[values[0]]=(events-len(writes),len(writes))
 assert list(csv.DictReader(io.StringIO(read('compiled/verdict.csv'))))==[{'cases':'640','errors':'0'}]
 rows=[]
 for a in csv.DictReader(io.StringIO(read('compiled/admission.csv'))):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log');matches=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
  work,limit,maximum,total,peak=map(int,matches[-1]);assert limit==1000000
  lines=read(f'shape-{q}.log').splitlines();label=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values')
  _,_,source_loops,remaining_loops,cuts,spills=map(int,lines[label+1].split(','));slots=int(next(line.split(',')[1] for line in lines if line.startswith('record_slots,')))
  selected=[c for c in cases if int(c['quantum'])==q];independent=int("('radix_step') is safe for any args" in log)
  if q:assert int(a['rc'])==0 and independent and int(a['record_slots'])==slots
  else:assert int(a['rc'])!=0 and 'infinite loop detected at insn 57' in log
  rows.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=slots*8,output_cells=2,spills=spills,source_loops=source_loops,remaining_loops=remaining_loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(f"('parser_group_{q}') is safe for any args" in log),cases=len(selected),pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),reads=sum(event_counts[int(c['id'])][0] for c in selected),output_writes=sum(event_counts[int(c['id'])][1] for c in selected),events=sum(int(c['events']) for c in selected),publications=sum(int(c['publications']) for c in selected),maximum_events=max([int(c['events']) for c in selected] or [0]),errors=0,rejection='infinite loop at insn 57' if not q else '',raw=str(raw)))
 attempts=[dict(stage='initial extraction',host_rc=1,native_rc='',compiled_rc='',reported=0,diagnostic='prepared 210138 module absent; no object or guest',raw='results/proto-radix-lookup-verified-steps-20261011-01'),dict(stage='retained unit inspection',host_rc=0,native_rc='',compiled_rc='',reported=0,diagnostic='saved selected radix unit inspected; no object or guest',raw='results/proto-radix-lookup-verified-steps-20261011-02'),dict(stage='returning-step run',host_rc=json.loads(read('shape-build.log').splitlines()[0])['rc'],native_rc=read('native/control.rc').strip(),compiled_rc=read('compiled/control.rc').strip(),reported=1,diagnostic='first build and both guests pass with expected unsplit refusal',raw=str(raw))]
 for name,data in [('measurements.csv',rows),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print('320 native histories / 640 JIT completions preserve answers, both outputs, all source events and final inputs')
if __name__=='__main__':main()
