#!/usr/bin/env python3
"""Check every ordered source read, source back edge and completed private call."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==384 and len(cases)==768
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced']==n['expected'] and n['errors']==n['input_errors']==n['traps']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(n['id']) and result==int(n['result'])
  trace=[words[i:i+3] for i in range(3,len(words),3)];assert len(trace)==count==int(n['events'])
  cursor=0
  def take(off,flags):
   nonlocal cursor
   x=trace[cursor];cursor+=1;assert x[:2]==[off,flags],(identity,cursor,x,off,flags);return x[2]
  first=take(2024,528);current=BASE+2024;visited=skipped=validation=0;expected=0;seen=[]
  if first!=current:
   while True:
    node=take(current-BASE,528)
    if node==BASE+2024:break
    assert node not in seen;seen.append(node);visited+=1
    running=take(node-BASE-892,8)
    if running:skipped+=1;current=node;continue
    expected=node-944
    cpu=take(2664,8);task_cpu=take(node-BASE-924,8);assert cpu==task_cpu==int(n['cpu'])
    assert take(16,528)!=expected
    nr=take(node-BASE-160,8);assert 2<=nr<0x80000000
    assert take(node-BASE-840,8)==1
    assert take(node-BASE-836,8)<100
    validation=6;break
  assert cursor==count and expected==result
  assert visited==skipped+int(bool(result))
  edges.append(dict(id=identity,nodes=n['nodes'],pattern=n['pattern'],cpu=n['cpu'],layout=n['layout'],visited=visited,skipped=skipped,backedges=skipped,validation_reads=validation,events=count,result=result,raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];assert c['events']==n['events'] and c['result']==c['oracle']==n['result']
  assert int(c['calls'])==int(c['pending'])+3
  assert int(c['phase1'])==int(c['pending']) and all(c[f'phase{i}']=='0' for i in range(2,9))
  if c['quantum']=='1':assert int(c['pending'])==e['backedges']
 assert table('compiled/verdict.csv')==[{'cases':'768','admitted':'2','errors':'0'}]
 original={int(x['quantum']):x for x in table('compiled/admission.csv')};assert set(original)=={0,1,16}
 rows=[]
 for q,x in original.items():
  log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('rt_pushable_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(x['rc'])<0;rejection=next(line.strip() for line in log.splitlines() if 'infinite loop detected' in line or 'too complex' in line or 'too large' in line)
  lines=read(f'shape-{q}.log').splitlines();assert all(v in lines for v in ('inlined_calls,0','promoted_locals,0','diagnostic_trap_paths,5'))
  k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','))
  assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0)) and record==slots*8
  if q:assert record==112 and spills==8 and 'phase,1,pick_next_pushable_task.bb.1' in lines
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(384 if q else 0)
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));assert selection['blocker']['functions']==841 and selection['per_function']['admitted']==False
 priority=[dict(function='pick_next_pushable_task',wk_run=selection['wk_run'],busybox_paths=841,cause=selection['blocker']['cause'],original_admitted=0,original_admission_gain=0,new_operations=0)]
 boundary=[dict(source_latch='pick_next_pushable_task.bb.2',source_header='pick_next_pushable_task.bb.1',condition='on_cpu nonzero',resumption='read saved current node next link',executed_backedges=sum(e['backedges'] for e in edges),required_saved_values='runqueue pointer; list sentinel; current skipped node; phase',private_saved_cells=8,record_bytes=112,raw=str(raw))]
 for name,data in [('measurements.csv',rows),('boundaries.csv',boundary),('native-edges.csv',edges),('cases.csv',cases),('native.csv',native),('priority.csv',priority)]:
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original-native calls; {len(cases)} compiled comparisons; {sum(int(c["events"]) for c in cases)} ordered reads; zero errors')
if __name__=='__main__':main()
