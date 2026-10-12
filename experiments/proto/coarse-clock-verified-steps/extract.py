#!/usr/bin/env python3
"""Extract the coarse clock retry loop's stock loads and native pairs."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));cases=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
 assert len(native)==294 and len(cases)==588
 assert all(n['sec']==n['held_original_sec'] and n['nsec']==n['held_original_nsec'] and n['errors']=='0' and n['floor_reads']=='1' for n in native)
 assert all(int(v)==0 for c in cases for k,v in c.items() if k.endswith('_errors'))
 for c in cases:
  n=native[int(c['id'])]
  assert all(c[k]==n[k] for k in ('odd_reads','retries','floor_advance','sec','nsec','attempts','reads','floor_reads'))
 assert list(csv.DictReader(io.StringIO(read('compiled/verdict.csv'))))==[dict(cases='588',errors='0')]
 assert sum(int(n['fresh_diff']) for n in native)==60
 oracle=read('native/oracle.txt').splitlines();event_counts=[]
 for n,line in zip(native,oracle):
  values=list(map(int,line.split()));assert values[0]==int(n['id']) and len(values)==7+256+16+3*int(n['reads'])
  events=[values[i:i+3] for i in range(7+256+16,len(values),3)]
  event_counts.append(dict(global_reads=sum(e[0]<65536 for e in events),output_reads=sum(e[0]>=65536 and not e[1]&256 for e in events),output_writes=sum(bool(e[1]&256) for e in events)))
 rows=[]
 for a in csv.DictReader(io.StringIO(read('compiled/admission.csv'))):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log')
  matches=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
  work,limit,maximum,total,peak=map(int,matches[-1]);assert limit==1000000
  lines=read(f'shape-{q}.log').splitlines();label=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values')
  slots,record,source_loops,remaining_loops,cuts,spills=map(int,lines[label+1].split(','))
  selected=[c for c in cases if int(c['quantum'])==q];independent=int("('clock_step') is safe for any args" in log)
  if q:assert int(a['rc'])==0 and independent
  else:assert int(a['rc'])!=0 and 'infinite loop detected' in log
  rows.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=int(a['record_slots'])*8,spills=spills,source_loops=source_loops,remaining_loops=remaining_loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(f"('parser_group_{q}') is safe for any args" in log),cases=len(selected),pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),pending_with_output=sum(int(c['pending_with_output']) for c in selected),reads=sum(int(c['reads']) for c in selected),maximum_reads=max([int(c['reads']) for c in selected] or [0]),global_reads=sum(event_counts[int(c['id'])]['global_reads'] for c in selected),output_reads=sum(event_counts[int(c['id'])]['output_reads'] for c in selected),output_writes=sum(event_counts[int(c['id'])]['output_writes'] for c in selected),errors=0,rejection=next((line for line in log.splitlines() if 'infinite loop detected' in line),''),raw=str(raw)))
 attempt=dict(attempt=1,host_shape_rc=json.loads(read('shape-build.log').splitlines()[0])['rc'],native_rc=read('native/control.rc').strip(),compiled_rc=read('compiled/control.rc').strip(),diagnostic='first build and both KVM guests pass; expected unsplit refusal retained',raw=str(raw))
 layout=[dict(global_name=r[0],offset=int(r[1]),width=int(r[2])) for r in csv.reader(read('shape-1.log').splitlines()) if len(r)==3 and r[0] in ('mg_floor','timekeeper_data')]
 for name,data in [('measurements.csv',rows),('cases.csv',cases),('native.csv',native),('attempts.csv',[attempt]),('layout.csv',layout)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print('294 native staged calls / 588 native snapshot controls / 588 JIT completions; all events and outputs match')
if __name__=='__main__':main()
