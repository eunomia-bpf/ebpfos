#!/usr/bin/env python3
"""Recover four loop edges and full UTF output from native access history."""
import argparse,csv,gzip,io,json,re
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
TABLE=64;INPUT=512;OUTPUT=2048;OUTPUT_BYTES=1032

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(name,data):
  with (HERE/name).open('w') as f:
   w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==1976 and len(cases)==3952
 assert rows('compiled/verdict.csv')==[dict(cases='3952',admitted='2',errors='0')]
 edges=[];sequences={}
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced_result']==n['expected'] and n['errors']==n['input_errors']==n['output_errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3];output=words[3:3+OUTPUT_BYTES]
  assert identity==int(n['id']) and (result,count)==(int(n['result']),int(n['events']))
  events=[words[i:i+3] for i in range(3+OUTPUT_BYTES,len(words),3)];assert len(events)==count
  cursor=index=op=low=invalid_high=pairs=completed=peeks=0;remaining=int(n['inlen']);available=int(n['maxout']);sequence=[];wanted=[0xa5]*OUTPUT_BYTES;reason='guard'
  def take(off,flags):
   nonlocal cursor
   e=events[cursor];cursor+=1;assert e[:2]==[off,flags],(identity,cursor,e,off,flags);return e[2]
  def unit(i):
   v=take(INPUT+2*i,4);assert v<=65535
   return ((v&255)<<8)|(v>>8) if n['endian']=='2' else v
  while remaining>0 and available>0:
   u=unit(index)
   if not u:reason='nul';break
   index+=1;remaining-=1
   if 0xd800<=u<=0xdfff:
    if u>=0xdc00:
     low+=1
     if remaining>0:sequence.append(2);continue
     reason='ignored_input_end';break
    if remaining<=0:reason='incomplete_pair';break
    v=unit(index);peeks+=1
    if not 0xdc00<=v<=0xdfff:invalid_high+=1;sequence.append(2);continue
    u=0x10000+((u-0xd800)<<10)+(v-0xdc00);index+=1;remaining-=1;pairs+=1
   encoded=chr(u).encode('utf-8');width=len(encoded)
   if u>127:
    overflow=False
    for table_index in range(min(available,6)):
     mask=take(TABLE+32*table_index+16,16);assert mask==[0x7f,0x7ff,0xffff,0x1fffff,0x3ffffff,0x7fffffff][table_index]
     if mask>=u:break
     if table_index==min(available-1,5):overflow=True;break
     sequence.append(3)
    if overflow:reason='output_overflow';break
    shift=take(TABLE+32*table_index+8,8);cval=take(TABLE+32*table_index+4,8)
    assert table_index+1==width and shift==6*(width-1) and cval==[0,0xc0,0xe0,0xf0,0xf8,0xfc][table_index]
   for j,byte in enumerate(encoded):
    value=take(OUTPUT+op+j,258);assert value==byte;wanted[op+j]=byte
    if j>=1 and j+1<width:sequence.append(4)
   op+=width;available-=width;completed+=1
   if remaining>0 and available>0:sequence.append(1)
   else:reason='capacity_end' if available<=0 else 'input_end'
  assert cursor==count and wanted==output and op==result
  writes=sum(bool(e[1]&256) for e in events);assert writes==result
  phases=Counter(sequence);sequences[identity]=sequence
  edges.append(dict(id=identity,kind=n['kind'],endian=n['endian'],inlen=n['inlen'],maxout=n['maxout'],units=n['units'],null_input=n['null_input'],null_output=n['null_output'],result=result,reads=count-writes,writes=writes,input_consumed=index,characters=completed,low_ignored=low,invalid_high=invalid_high,pair_peeks=peeks,pairs=pairs,phase1=phases[1],phase2=phases[2],phase3=phases[3],phase4=phases[4],reason=reason,raw=str(raw)))
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];q=int(c['quantum']);sequence=sequences[int(c['id'])];phases=Counter(sequence[q-1::q])
  assert c['result']==c['oracle']==n['result'] and c['events']==n['events']
  assert int(c['pending'])==len(sequence)//q and int(c['calls'])==int(c['pending'])+3
  assert [int(c[f'phase{i}']) for i in range(1,5)]==[phases[i] for i in range(1,5)]
 measured=[]
 for r in rows('compiled/admission.csv'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert r['rc']=='0' and all("('"+name+"') is safe for any args" in log for name in ('reference_step','probe_read','probe_write','write_byte'))
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(r['rc'])<0;rejection=next(l for l in log.splitlines() if 'infinite loop' in l or 'too complex' in l or 'too large' in l)
  text=read(f'shape-{q}.log');m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',text);assert m
  cells,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==4 and (remaining,cuts)==((0,4) if q else (4,0))
  if q:assert (cells,size,spills)==(68,544,62)
  selected=[c for c in cases if int(c['quantum'])==q];selected_edges=edges if q else []
  measured.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],map_bytes=r['map_bytes'],record_bytes=size,spills=spills,source_loops=loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q>0),independent_group=int(q==16),cases=len(selected),reads=sum(e['reads'] for e in selected_edges),writes=sum(e['writes'] for e in selected_edges),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 specs=[(1,'utf16s_to_utf8s.bb.15 -> utf16s_to_utf8s.bb.2','utf16s_to_utf8s.bb.2','next input %119 remaining input %118 next output %121 remaining capacity %120; assign PHIs %21 %22 %19 %20','begin next completed-character iteration with new input/output state'),(2,'utf16s_to_utf8s.bb.7 -> utf16s_to_utf8s.bb.3','utf16s_to_utf8s.bb.3','input %40 remaining %39 into PHIs %23 %24; preserve output %19 capacity %20 endian %18','read current input again after ignored surrogate; invalid high leaves its peeked successor unconsumed before resumption'),(3,'utf32_to_utf8.bb.7.i -> utf32_to_utf8.bb.4.i','utf32_to_utf8.bb.4.i','next table entry %105 into PHI %71 incremented width %73 into PHI %72; codepoint %63 table limit %70 output/input state','read next table mask; output bytes remain untouched by width search'),(4,'utf32_to_utf8.bb.6.i -> utf32_to_utf8.bb.6.i','utf32_to_utf8.bb.6.i','decremented shift %96 and advanced output %97 into PHIs %94 %95; codepoint %63 chosen width %73 and outer input/output state','write next continuation byte after existing prefix; do not repeat leading or previous continuation byte')]
 boundaries=[]
 for phase,edge,header,saved,resume in specs:
  total=sum(e[f'phase{phase}'] for e in edges);assert total==sum(int(c[f'phase{phase}']) for c in cases if c['quantum']=='1')
  boundaries.append(dict(phase=phase,source_edge=edge,header=header,executed_backedges=total,cases=sum(e[f'phase{phase}']>0 for e in edges),saved_state=saved,resume=resume,raw=str(raw)))
 coverage=[]
 for category,predicate in [('guard',lambda e:e['reason']=='guard'),('nul',lambda e:e['reason']=='nul'),('output_overflow',lambda e:e['reason']=='output_overflow'),('incomplete_pair',lambda e:e['reason']=='incomplete_pair'),('ignored_low',lambda e:e['low_ignored']>0),('invalid_high',lambda e:e['invalid_high']>0),('valid_pair',lambda e:e['pairs']>0),('continuation_cut',lambda e:e['phase4']>0),('big_endian',lambda e:e['endian']=='2'),('default_endian',lambda e:e['endian']=='7'),('null_argument',lambda e:e['null_input']=='1' or e['null_output']=='1'),('257_units',lambda e:e['units']=='257'),('large_input_count',lambda e:e['inlen']=='2147483647'),('large_output_count',lambda e:e['maxout']=='2147483647')]:
  subset=[e for e in edges if predicate(e)];assert subset,category
  coverage.append(dict(category=category,cases=len(subset),reads=sum(e['reads'] for e in subset),writes=sum(e['writes'] for e in subset),backedges=sum(sum(e[f'phase{i}'] for i in range(1,5)) for e in subset),raw=str(raw)))
 assert 'layout,utf8_table,32' in read('source-layout-reduction.log')
 sel=json.loads(read('selection.json'));assert not sel['previous_measured_readmes']
 priority=[dict(function='utf16s_to_utf8s',wk_run=sel['wk_run'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],original_admitted=int(sel['per_function']['admitted']),original_admission_gain=0,new_operations=0)]
 for name,data in [('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('priority.csv',priority),('native.csv',native),('cases.csv',cases)]:write(name,data)
 print(json.dumps(dict(original_native_calls=len(native),compiled_comparisons=len(cases),reads=sum(m['reads'] for m in measured),writes=sum(m['writes'] for m in measured),backedges=[sum(e[f'phase{i}'] for e in edges) for i in range(1,5)],errors=0,measured=measured)))
if __name__=='__main__':main()
