#!/usr/bin/env python3
"""Check original/native/JIT name results, complete read order and exact cuts."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==90 and len(cases)==180
 assert all(n['errors']=='0' and n['result']==n['original']==n['expected'] for n in native)
 edges=[]
 for line in read('native/oracle.txt').splitlines():
  v=list(map(int,line.split()));id,result,count=v[:3];trace=[v[i:i+3] for i in range(3,len(v),3)];n=native[id];length=int(n['actual_length']);matched=int(n['matched_bytes']);assert len(trace)==count and result==int(n['result'])
  expected_offsets=list(range(length+1));pairs=matched+(result==0)
  for i in range(pairs):expected_offsets.extend([i,8192+i])
  assert [t[0] for t in trace]==expected_offsets and all(t[1]==2 for t in trace)
  assert trace[length][2]==0 and all(trace[i][2]!=0 for i in range(length))
  comparison=trace[length+1:];normal=lambda x:95 if x==45 else x
  for i in range(matched):assert normal(comparison[2*i][2])==normal(comparison[2*i+1][2])
  if not result:assert normal(comparison[-2][2])!=normal(comparison[-1][2])
  edges.append(dict(id=id,length_edges=length,comparison_edges=max(0,matched-1),reads=count,result=result))
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];q=int(c['quantum']);assert q in (1,16)
  assert (c['result'],c['reads'])==(n['result'],n['reads']);assert int(c['pending'])==(e['length_edges']+e['comparison_edges'])//q
  assert int(c['calls'])==int(c['pending'])+3 and int(c['phase1'])+int(c['phase2'])==int(c['pending'])
  if q==1:assert (int(c['phase1']),int(c['phase2']))==(e['length_edges'],e['comparison_edges'])
 assert rows('compiled/verdict.csv')==[{'cases':'180','errors':'0'}]
 measured=[];boundaries=[]
 for r in rows('compiled/admission.csv'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  shape=read(f'shape-{q}.log');m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',shape);assert m
  slots,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==2 and (remaining,cuts)==((0,2) if q else (2,0));selected=[c for c in cases if int(c['quantum'])==q]
  if q:
   assert r['rc']=='0' and "('parameter_name_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   assert (slots,size,spills)==(19,152,13);rejection=''
   if q==1:
    for phase,latch,header in re.findall(r'source_edge,(\d+),([^\n,]+),([^\n,]+)',shape):
     key={1:'length_edges',2:'comparison_edges'}[int(phase)];boundaries.append(dict(phase=phase,latch=latch,header=header,native_taken_backedges=sum(e[key] for e in edges),jit_pending_returns=sum(int(c['phase'+phase]) for c in selected),raw=str(raw)))
  else:
   m=re.search(r'infinite loop detected at insn \d+|The sequence of \d+ jumps is too complex\.|BPF program is too large\. Processed \d+ insn',log);assert m;rejection=m.group()
   assert r['rc']==('-7' if rejection.startswith('BPF program is too large') else '-22')
  measured.append(dict(quantum=q,load_rc=r['rc'],rejection=rejection,instructions=r['instructions'],jit_bytes=r['jit_bytes'],record_bytes=size,spills=spills,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q!=0),independent_group=int(q==16),cases=len(selected),reads=sum(int(c['reads']) for c in selected),pending=sum(int(c['pending']) for c in selected),errors=0,raw=str(raw)))
 sel=json.loads(read('selection.json'));priority=[dict(function='parameq',wk_archive=sel['wk_archive'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],new_operations=0)]
 attempts=[dict(attempt='preflight',stage='one recursive canonical extraction',native_rc='unrun',compiled_rc='unrun',raw='results/proto-parameq-20261013-preflight'),dict(attempt='01',stage='first build and separate native/JIT KVM pass; initial extraction errno corrected without rerun',native_rc=0,compiled_rc=0,raw=str(raw))]
 for name,data in [('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('native.csv',native),('cases.csv',cases),('priority.csv',priority),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(json.dumps(dict(original_calls=len(native),comparisons=len(cases),reads=sum(int(c['reads']) for c in cases),pending=sum(int(c['pending']) for c in cases),errors=0,measurements=measured,boundaries=boundaries)))
if __name__=='__main__':main()
