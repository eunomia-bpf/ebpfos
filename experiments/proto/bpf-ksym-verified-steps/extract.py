#!/usr/bin/env python3
"""Audit retained KVM comparisons and reconstruct the original table visits."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==2592 and len(cases)==5184
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['final_original']==n['expected'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3]
  assert identity==int(n['id']) and result==int(n['result'])
  trace=[words[i:i+3] for i in range(3,3+count*3,3)];assert len(trace)==count==int(n['events'])
  cursor=0;outer=inner=visits=left=right=ends=0;answers=[]
  key_list=[0,0xfffff,0x100000,0x10001f,0x100020,0x100000+64*(int(n['nodes'])//2),0x100000+64*(int(n['nodes'])//2)+31,
   0x100000+64*(max(int(n['nodes']),1)-1)+31,0x100000+64*(max(int(n['nodes']),1)-1)+32,0x200000,0x200000+64*(int(n['nodes'])//2)+31,0xffffffffffffffff]
  key=key_list[int(n['query'])];sequence=int(n['sequence']);copy=sequence&1
  def take(off,flags):
   nonlocal cursor
   x=trace[cursor];cursor+=1;assert x[:2]==[off,flags],(identity,cursor,x,off);return x[2]
  for attempt in range(int(n['retries'])+1):
   seq=(sequence+2*attempt)&0xffffffff;assert take(0,8)==seq
   node=take(8+8*copy,528);answer=0
   while node:
    visits+=1;off=node-BASE;obj=off-544-24*copy;start=take(obj,16)
    if key<start:node=take(off+16,528);left+=1
    else:
     end=take(obj+8,16);ends+=1
     if key<=end:answer=BASE+obj;break
     node=take(off+8,528);right+=1
    if node:inner+=1
   changed=attempt<int(n['retries']);validation=take(0,8)
   assert validation==((seq+(2 if changed else 0))&0xffffffff)
   if changed:outer+=1
   else:assert answer==result
   answers.append(answer)
  control=words[3+count*3:];assert control==[int(n['retries']),sequence,int(n['retries'])+1,0]
  assert cursor==count
  edges.append(dict(id=identity,nodes=n['nodes'],shape=n['shape'],query=n['query'],retries=n['retries'],sequence=sequence,
   parity=copy,outer_backedges=outer,inner_backedges=inner,visits=visits,left_reads=left,right_reads=right,end_reads=ends,
   changed_result=int(n['initial_original']!=n['final_original']),discarded_positive=sum(bool(v) for v in answers[:-1]),
   accepted_positive=int(bool(result)),result=result,events=count,raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])]
  assert c['events']==n['events'] and c['result']==c['oracle']==n['result']
  assert int(c['calls'])==int(c['pending'])+3
  assert int(c['phase1'])+int(c['phase2'])==int(c['pending']) and all(c[f'phase{i}']=='0' for i in range(3,9))
  assert int(c['pending'])==(e['outer_backedges']+e['inner_backedges'])//int(c['quantum'])
  if c['quantum']=='1':assert int(c['phase1'])==e['outer_backedges'] and int(c['phase2'])==e['inner_backedges']
 assert table('compiled/verdict.csv')==[{'cases':'5184','admitted':'2','errors':'0'}]
 admission={int(x['quantum']):x for x in table('compiled/admission.csv')};assert set(admission)=={0,1,16}
 rows=[]
 for q,x in admission.items():
  log=read(f'compiled/{q}-verifier.log')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('ksym_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(x['rc'])<0;rejection=next(line.strip() for line in log.splitlines() if 'too complex' in line or 'infinite loop detected' in line)
  lines=read(f'shape-{q}.log').splitlines()
  assert 'source_edge,bpf_ksym_find.bb.8,bpf_ksym_find.bb.1' in lines
  k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','))
  assert loops==2 and (remaining,cuts)==((0,2) if q else (2,0)) and record==slots*8
  if q:assert record==160 and spills==14 and 'phase,1,bpf_ksym_find.bb.1' in lines
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(2592 if q else 0)
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],
   record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,
   peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),
   cases=len(selected),events=sum(int(c['events']) for c in selected),pending=sum(int(c['pending']) for c in selected),
   maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));assert selection['blocker']['functions']==841 and not selection['per_function']['admitted']
 priority=[dict(function='bpf_ksym_find',wk_run=selection['wk_run'],busybox_paths=841,
  cause=selection['blocker']['cause'],original_admitted=0,original_admission_gain=0,new_operations=0)]
 boundary=[dict(phase=phase,source_latch='bpf_ksym_find.bb.'+latch,source_header='bpf_ksym_find.bb.'+header,
  condition=condition,resumption=resume,executed_backedges=sum(e[column] for e in edges),
  required_saved_values=values,private_saved_cells=14,record_bytes=160,raw=str(raw))
  for phase,latch,header,condition,resume,column,values in [
   (1,'8','1','full sequence validation changed','resample sequence and selected root','outer_backedges','original query; phase; old source exit cells'),
   (2,'7','3','selected child is non-NULL','read start from already selected child','inner_backedges','original query; full sampled sequence; -24*copy displacement; selected child pointer; phase')]]
 # Describe the actual conservative record by following emitted stores through
 # integer/pointer conversions; this reports IR without changing it.
 ir=read('1.ll');start=ir.index('define i64 @ksym_step(');body=ir[start:ir.index('\n}',start)]
 fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
 definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value]
  conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  if reload:return 'reload word '+str(fields[reload[1]])
  return value
 stores={i:set() for i in range(20)}
 for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 semantic={0:'original address query',1:'unused',2:'unused',3:'unused',4:'phase 0 initial / 1 retry / 2 descent / 3 complete',5:'completed symbol address',6:'captured original address query',7:'sampled full 32-bit sequence',8:'selected copy index',9:'sampled selected root',10:'-24 times copy displacement',11:'current latch-node address',12:'selected left-field address',13:'selected right-field address',14:'already loaded child pointer',15:'current RB-node PHI',16:'selected child-field PHI',17:'tentative latch-node candidate PHI',18:'validated return PHI',19:'current RB-node cross-block reload'}
 saved=[dict(word=i,byte_offset=8*i,meaning=semantic.get(i,'conservative SSA or PHI temporary'),
  stored_values='; '.join(sorted(stores[i])),raw=str(raw)) for i in range(20)]
 for name,data in [('measurements.csv',rows),('boundaries.csv',boundary),('saved-state.csv',saved),('native-edges.csv',edges),
                   ('cases.csv',cases),('native.csv',native),('priority.csv',priority)]:
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)*2} original-native calls; {len(native)} observed histories; {len(cases)} compiled comparisons; {sum(int(c["events"]) for c in cases)} ordered reads; zero errors')
 print('Native outer/inner backedges',sum(e['outer_backedges'] for e in edges),sum(e['inner_backedges'] for e in edges))
if __name__=='__main__':main()
