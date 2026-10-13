#!/usr/bin/env python3
"""Recover list, package and string edges from original access histories."""
import argparse,csv,gzip,io,json,re
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000;MASK=(1<<64)-1
DATA=64;HEAD=72;GROUP=256;PACKAGE=1024;ELEMENT=2048;PAIR=8288;NAME=20768;QUERY=37408;POS=16

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(name,data):
  with (HERE/name).open('w') as f:w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==1278 and len(cases)==2556
 assert rows('compiled/verdict.csv')==[dict(cases='2556',admitted='2',errors='0')]
 edges=[];sequences=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced_result']==n['expected'] and n['position']==n['expected_position'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,position,count=words[:4]
  assert identity==int(n['id']) and (result,position,count)==(int(n['result']),int(n['position']),int(n['events']))
  events=[words[i:i+3] for i in range(4,len(words),3)];assert len(events)==count
  cursor=0;sequence=[];visited=0;matched=-1;writes=0;model=(-22)&MASK;output=0xface9876deadbeef
  def take(off,flags):
   nonlocal cursor
   e=events[cursor];cursor+=1;assert e[:2]==[off,flags],(identity,cursor,e,off,flags);return e[2]
  gate=int(n['gate']);groups=int(n['groups']);entries=int(n['count']);wanted=int(n['requested'])
  if gate not in (1,2):
   pointer=take(DATA,528);assert pointer==(0 if gate==3 else BASE+PACKAGE)
   if pointer:
    node=take(HEAD,528);assert node==(BASE+GROUP if groups else BASE+HEAD)
    for g in range(groups):
     assert node==BASE+GROUP+64*g
     package=take(node-BASE+24,528);assert package==BASE+PACKAGE+24*g
     length=take(package-BASE+4,8);assert length==entries
     if length:
      elements=take(package-BASE+8,528);assert elements==BASE+ELEMENT+24*65*g
      for i in range(length):
       flat=g*entries+i;visited+=1
       pair=take(elements-BASE+24*i+8,528);assert pair==BASE+PAIR+48*flat
       name=take(pair-BASE+8,528);assert name==BASE+NAME+64*flat
       j=0;equal=False
       while True:
        a=take(QUERY+j,2);b=take(name-BASE+j,2)
        assert a==(ord('a')+j%23 if j<int(n['length']) else 0)
        if a!=b:break
        if not a:equal=True;break
        sequence.append(3);j+=1
       if equal:
        matched=flat;model=0
        if wanted:
         actual=take(pair-BASE+24,8);assert actual==int(n['actual'])
         if wanted!=actual:model=(-71)&MASK
        if model==0 and n['null_output']=='0':
         output=take(POS,784);assert output==pair+24;writes=1
        break
       if i+1<length:sequence.append(2)
      if matched>=0:break
     node=take(node-BASE,528);assert node==(BASE+GROUP+64*(g+1) if g+1<groups else BASE+HEAD)
     if node!=BASE+HEAD:sequence.append(1)
  assert cursor==count and (model,output)==(result,position)
  assert sum(bool(e[1]&256) for e in events)==writes
  if writes:assert events[-1][:2]==[POS,784]
  counts=Counter(sequence);sequences.append(sequence)
  reason='success' if result==0 else 'wrong_type' if result==((-71)&MASK) else 'absent_or_invalid'
  edges.append(dict(id=identity,kind=n['kind'],groups=n['groups'],count=n['count'],length=n['length'],requested=n['requested'],actual=n['actual'],match=n['match'],null_output=n['null_output'],prefix=n['prefix'],duplicate=n['duplicate'],gate=n['gate'],result=result,position=position,reads=count-writes,writes=writes,visited=visited,first_match=matched,list_backedges=counts[1],package_backedges=counts[2],string_backedges=counts[3],reason=reason,raw=str(raw)))
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];sequence=sequences[int(c['id'])];q=int(c['quantum'])
  assert c['result']==c['oracle']==n['result'] and c['position']==c['expected_position']==n['position'] and c['events']==n['events']
  expected=Counter(sequence[q-1::q]);assert int(c['pending'])==len(sequence)//q and int(c['calls'])==int(c['pending'])+3
  assert tuple(int(c[f'phase{i}']) for i in (1,2,3))==tuple(expected[i] for i in (1,2,3))
 measured=[];headers=None
 for r in rows('compiled/admission.csv'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert r['rc']=='0' and "('property_step') is safe for any args" in log and "('probe_read') is safe for any args" in log and "('probe_write') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(r['rc'])<0;rejection=next(l for l in log.splitlines() if 'infinite loop' in l or 'too complex' in l or 'too large' in l)
  text=read(f'shape-{q}.log');m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',text);assert m
  cells,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==3 and (remaining,cuts)==((0,3) if q else (3,0))
  if q:
   assert (cells,size,spills)==(37,296,31);found=dict((int(n),h) for n,h in re.findall(r'^phase,(\d+),(.+)$',text,re.M))
   assert found=={1:'acpi_data_get_property.bb.4',2:'acpi_data_get_property.bb.7',3:'strcmp.bb.1.i'}
   if headers:assert headers==found
   headers=found
  selected=[c for c in cases if int(c['quantum'])==q]
  measured.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],map_bytes=r['map_bytes'],record_bytes=size,spills=spills,source_loops=loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q>0),independent_group=int(q==16),cases=len(selected),reads=sum(edges[int(c['id'])]['reads'] for c in selected),writes=sum(edges[int(c['id'])]['writes'] for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 boundaries=[]
 for phase,origin,key,saved,resume in [
  (1,'acpi_data_get_property.bb.3 -> acpi_data_get_property.bb.4','list_backedges','already-read next properties node %27; list sentinel %20; source query %6/type %9/output %12','header PHI %29 takes next node; read its properties and count'),
  (2,'acpi_data_get_property.bb.6 -> acpi_data_get_property.bb.7','package_backedges','incremented property index %44; elements %42/count %43; enclosing list node and call arguments','header PHI %46 takes next index; load that property pair and name'),
  (3,'strcmp.bb.3.i -> strcmp.bb.1.i','string_backedges','advanced query/name cursors %67/%66 after equal nonzero bytes; current pair %50; outer indexes and call arguments','header PHIs %55/%56 take advanced cursors; compare next bytes')]:
  count=sum(e[key] for e in edges);assert count==sum(int(c[f'phase{phase}']) for c in cases if c['quantum']=='1')
  boundaries.append(dict(phase=phase,source_edge=origin,header=headers[phase],executed_backedges=count,cases=sum(e[key]>0 for e in edges),saved_state=saved,resume=resume,output_writes_before_pending=0,raw=str(raw)))
 coverage=[]
 for category,predicate in [('success',lambda e:e['result']==0),('wrong_type',lambda e:e['reason']=='wrong_type'),('absent_or_invalid',lambda e:e['reason']=='absent_or_invalid'),('optional_output',lambda e:e['null_output']=='1'),('empty_list',lambda e:e['groups']=='0'),('empty_package',lambda e:e['count']=='0'),('empty_name',lambda e:e['length']=='0'),('long_common_prefix',lambda e:e['prefix']=='1'),('duplicate_name',lambda e:e['duplicate']=='1'),('null_data',lambda e:e['gate']=='1'),('null_name',lambda e:e['gate']=='2'),('null_data_pointer',lambda e:e['gate']=='3'),('65_properties',lambda e:e['count']=='65')]:
  subset=[e for e in edges if predicate(e)];assert subset
  coverage.append(dict(category=category,cases=len(subset),reads=sum(e['reads'] for e in subset),writes=sum(e['writes'] for e in subset),list_backedges=sum(e['list_backedges'] for e in subset),package_backedges=sum(e['package_backedges'] for e in subset),string_backedges=sum(e['string_backedges'] for e in subset),raw=str(raw)))
 layout=read('source-layout-reduction.log');assert all(f'layout,{name},{size}' in layout for name,size in [('acpi_device_data',48),('acpi_device_properties',40),('acpi_object',24),('list_head',16)])
 sel=json.loads(read('selection.json'));priority=[dict(function='acpi_data_get_property',wk_run=sel['wk_run'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],original_admitted=int(sel['per_function']['admitted']),original_admission_gain=0,new_operations=0)]
 for name,data in [('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('priority.csv',priority),('native.csv',native),('cases.csv',cases)]:write(name,data)
 print(json.dumps(dict(original_native_calls=len(native),compiled_comparisons=len(cases),reads=sum(m['reads'] for m in measured),writes=sum(m['writes'] for m in measured),errors=0,measured=measured)))
if __name__=='__main__':main()
