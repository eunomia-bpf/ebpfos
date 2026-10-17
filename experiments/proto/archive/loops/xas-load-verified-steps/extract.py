#!/usr/bin/env python3
"""Extract stock verification and actual XArray result/cursor/event pairs."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name,root=raw):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));cases=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
 assert len(native)==1278 and len(cases)==2556
 assert all(n['result']==n['original_result'] and int(n['errors'])==int(n['cursor_errors'])==int(n['input_errors'])==0 for n in native)
 assert all(int(v)==0 for c in cases for k,v in c.items() if k.endswith('_errors'))
 for c in cases:
  n=native[int(c['id'])];assert all(c[k]==n[k] for k in ('depth','kind','mode','wanted','index','result','events','xa','xa_index','packed','node','alloc','update','lru'))
 event_counts={}
 for line in read('native/oracle.txt').splitlines():
  v=list(map(int,line.split()));assert len(v)==10+v[2]*3
  tree=cursor=writes=0
  for i in range(v[2]):
   offset,kind,_=v[10+i*3:13+i*3]
   if kind&256:assert 65536<=offset<65592;writes+=1
   elif offset>=65536:assert offset<65592;cursor+=1
   else:tree+=1
  event_counts[v[0]]=(tree,cursor,writes)
 assert list(csv.DictReader(io.StringIO(read('compiled/verdict.csv'))))==[{'cases':'2556','errors':'0'}]
 rows=[]
 for a in csv.DictReader(io.StringIO(read('compiled/admission.csv'))):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log');matches=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
  work,limit,maximum,total,peak=map(int,matches[-1]);assert limit==1000000
  lines=read(f'shape-{q}.log').splitlines();label=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values')
  _,_,source_loops,remaining_loops,cuts,spills=map(int,lines[label+1].split(','));slots=int(next(l.split(',')[1] for l in lines if l.startswith('record_slots,')))
  selected=[c for c in cases if int(c['quantum'])==q];independent=int("('load_step') is safe for any args" in log)
  if q:assert int(a['rc'])==0 and independent and int(a['record_slots'])==slots
  else:assert int(a['rc'])!=0 and 'infinite loop detected at insn 165' in log
  rows.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=slots*8,cursor_bytes=56,spills=spills,source_loops=source_loops,remaining_loops=remaining_loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(f"('parser_group_{q}') is safe for any args" in log),cases=len(selected),pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),tree_reads=sum(event_counts[int(c['id'])][0] for c in selected),cursor_reads=sum(event_counts[int(c['id'])][1] for c in selected),cursor_writes=sum(event_counts[int(c['id'])][2] for c in selected),events=sum(int(c['events']) for c in selected),maximum_events=max([int(c['events']) for c in selected] or [0]),errors=0,rejection='infinite loop at insn 165' if not q else '',raw=str(raw)))
 attempts=[];prefix=raw.name.rsplit('-',1)[0]
 for number in range(1,int(raw.name.rsplit('-',1)[1])+1):
  root=raw.parent/f'{prefix}-{number:02d}'
  attempts.append(dict(attempt=number,host_shape_rc=json.loads(read('shape-build.log',root).splitlines()[0])['rc'],native_rc=read('native/control.rc',root).strip() if (root/'native/control.rc.gz').exists() else '',compiled_rc=read('compiled/control.rc',root).strip() if (root/'compiled/control.rc.gz').exists() else '',reported=int(root==raw),diagnostic='C++ auto declaration mixed IntegerType and Type; no object or guest' if number==1 else 'first corrected build and both guests pass; expected unsplit refusal',raw=str(root)))
 for name,data in [('measurements.csv',rows),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print('1278 original-native / 2556 JIT comparisons preserve answers, all cursor bytes, ordered events and input tables')
if __name__=='__main__':main()
