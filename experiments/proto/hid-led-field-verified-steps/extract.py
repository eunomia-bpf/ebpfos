#!/usr/bin/env python3
"""Recover report, field and usage progress and the first returned field."""
import argparse,csv,gzip,io,json,re
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000;HEAD=2224;REPORT=16448;REPORT_STRIDE=2176;FIELD=25152;FIELD_STRIDE=192;MISS=75072;HIT=82268

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(name,data):
  with (HERE/name).open('w') as f:w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==733 and len(cases)==1466
 assert rows('compiled/verdict.csv')==[dict(cases='1466',admitted='2',errors='0')]
 edges=[];sequences=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced_result']==n['expected'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3]
  assert identity==int(n['id']) and (result,count)==(int(n['result']),int(n['events']))
  events=[words[i:i+3] for i in range(3,len(words),3)];assert len(events)==count
  cursor=0;sequence=[];visited_fields=visited_usages=empty_fields=0;found_field=found_usage=-1;model=0
  def take(off,flags):
   nonlocal cursor
   e=events[cursor];cursor+=1;assert e[:2]==[off,flags],(identity,cursor,e,off,flags);return e[2]
  reports=int(n['reports']);fields=int(n['fields']);usages=int(n['usages'])
  node=take(HEAD,528);assert node==(BASE+REPORT if reports else BASE+HEAD)
  for r in range(reports):
   assert node==BASE+REPORT+REPORT_STRIDE*r
   length=take(node-BASE+2120,8);assert length==fields
   for i in range(length):
    flat=r*fields+i;visited_fields+=1
    field=take(node-BASE+64+8*i,528);assert field==BASE+FIELD+FIELD_STRIDE*flat
    count=take(field-BASE+24,8);assert count==(0 if n['kind']=='5' and flat%3==0 else usages)
    if not count:empty_fields+=1
    else:
     array=take(field-BASE+16,528)
     matches=flat==int(n['match_field']) or (n['duplicate']=='1' and flat+1==reports*fields)
     assert array==BASE+(HIT if matches else MISS)
     for j in range(count):
      value=take(array-BASE+28*j+16,2);visited_usages+=1
      expected=17 if matches and j==int(n['match_usage']) else [0,16,255][int(n['variant'])]
      assert value==expected
      if value==17:model=field;found_field=flat;found_usage=j;break
      if j+1<count:sequence.append(3)
     if model:break
    if i+1<length:sequence.append(2)
   if model:break
   node=take(node-BASE,528);assert node==(BASE+REPORT+REPORT_STRIDE*(r+1) if r+1<reports else BASE+HEAD)
   if node!=BASE+HEAD:sequence.append(1)
  assert cursor==len(events) and model==result and not any(e[1]&256 for e in events)
  counts=Counter(sequence);sequences.append(sequence)
  edges.append(dict(id=identity,kind=n['kind'],reports=n['reports'],fields=n['fields'],usages=n['usages'],variant=n['variant'],match_field=n['match_field'],match_usage=n['match_usage'],duplicate=n['duplicate'],result=result,reads=len(events),visited_fields=visited_fields,visited_usages=visited_usages,empty_fields=empty_fields,first_field=found_field,first_usage=found_usage,report_backedges=counts[1],field_backedges=counts[2],usage_backedges=counts[3],raw=str(raw)))
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];sequence=sequences[int(c['id'])];q=int(c['quantum'])
  assert c['result']==c['oracle']==n['result'] and c['events']==n['events']
  expected=Counter(sequence[q-1::q]);assert int(c['pending'])==len(sequence)//q and int(c['calls'])==int(c['pending'])+3
  assert tuple(int(c[f'phase{i}']) for i in (1,2,3))==tuple(expected[i] for i in (1,2,3))
 measured=[];headers=None
 for r in rows('compiled/admission.csv'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert r['rc']=='0' and "('led_step') is safe for any args" in log and "('probe_read') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(r['rc'])<0;rejection=next(l for l in log.splitlines() if 'infinite loop' in l or 'too complex' in l or 'too large' in l)
  text=read(f'shape-{q}.log');m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',text);assert m
  cells,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==3 and (remaining,cuts)==((0,3) if q else (3,0))
  if q:
   assert (cells,size,spills)==(23,184,17);found=dict((int(n),h) for n,h in re.findall(r'^phase,(\d+),(.+)$',text,re.M))
   assert found=={1:'hidinput_get_led_field.bb.2',2:'hidinput_get_led_field.bb.3',3:'hidinput_get_led_field.bb.6'}
   if headers:assert headers==found
   headers=found
  selected=[c for c in cases if int(c['quantum'])==q]
  measured.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],map_bytes=r['map_bytes'],record_bytes=size,spills=spills,source_loops=loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q>0),independent_group=int(q==16),cases=len(selected),reads=sum(int(c['events']) for c in selected),writes=0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 boundaries=[]
 for phase,origin,key,saved,resume in [
  (1,'hidinput_get_led_field.bb.1 -> hidinput_get_led_field.bb.2','report_backedges','already-read next report %11; report-list sentinel %4','report PHI %13 takes next report; read maxfield'),
  (2,'hidinput_get_led_field.bb.7 -> hidinput_get_led_field.bb.3','field_backedges','incremented field index %43; report %13 and maxfield %17','field-index PHI %19 takes next index; read that field and maxusage'),
  (3,'hidinput_get_led_field.bb.5 -> hidinput_get_led_field.bb.6','usage_backedges','incremented usage index %34; usage base %33/maxusage %28; exact current field %24; outer report/field positions','usage-index PHI %36 takes next index; read next usage type without reloading current field')]:
  count=sum(e[key] for e in edges);assert count==sum(int(c[f'phase{phase}']) for c in cases if c['quantum']=='1')
  boundaries.append(dict(phase=phase,source_edge=origin,header=headers[phase],executed_backedges=count,cases=sum(e[key]>0 for e in edges),saved_state=saved,resume=resume,source_writes=0,raw=str(raw)))
 coverage=[]
 for category,predicate in [('found',lambda e:e['result']!=0),('missing',lambda e:e['result']==0),('empty_report_list',lambda e:e['reports']=='0'),('empty_report',lambda e:e['fields']=='0'),('empty_usage_array',lambda e:e['usages']=='0'),('interspersed_empty_fields',lambda e:e['kind']=='5'),('duplicate_led_fields',lambda e:e['duplicate']=='1'),('high_byte_types',lambda e:e['variant']=='2'),('65_fields_and_usages',lambda e:e['fields']=='65' and e['usages']=='65'),('256_fields',lambda e:e['fields']=='256'),('257_usages',lambda e:e['usages']=='257')]:
  subset=[e for e in edges if predicate(e)];assert subset
  coverage.append(dict(category=category,cases=len(subset),reads=sum(e['reads'] for e in subset),report_backedges=sum(e['report_backedges'] for e in subset),field_backedges=sum(e['field_backedges'] for e in subset),usage_backedges=sum(e['usage_backedges'] for e in subset),raw=str(raw)))
 layout=read('source-layout-reduction.log');assert all(f'layout,{name},{size}' in layout for name,size in [('hid_device',7320),('hid_report_enum',2072),('hid_report',2144),('hid_field',136),('hid_usage',28),('list_head',16)])
 sel=json.loads(read('selection.json'));priority=[dict(function='hidinput_get_led_field',wk_run=sel['wk_run'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],original_admitted=int(sel['per_function']['admitted']),original_admission_gain=0,new_operations=0)]
 for name,data in [('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('priority.csv',priority),('native.csv',native),('cases.csv',cases)]:write(name,data)
 print(json.dumps(dict(original_native_calls=len(native),compiled_comparisons=len(cases),reads=sum(m['reads'] for m in measured),errors=0,measured=measured)))
if __name__=='__main__':main()
