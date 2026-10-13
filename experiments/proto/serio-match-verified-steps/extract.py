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
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==2240 and len(cases)==4480
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced']==n['expected'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(n['id']) and result==int(n['result'])
  trace=[words[i:i+3] for i in range(3,len(words),3)];assert len(trace)==count==int(n['events'])
  cursor=0;row=4096;visited=skipped=0;sentinel_reads=0;expected=0;port_reads=[0,0,0,0];wildcards=[0,0,0,0];failed_fields=[0,0,0,0];repeated_proto=0
  def take(off):
   nonlocal cursor
   x=trace[cursor];cursor+=1;assert x[:2]==[off,2],(identity,cursor,x,off);return x[2]
  while True:
   visited+=1;kind=take(row);proto_once=False
   if kind==0:
    proto=take(row+3)
    if proto==0:sentinel_reads=2;break
    proto_once=True
   match=True
   for position,field in enumerate([0,3,1,2]):
    value=kind if field==0 else take(row+field)
    if field==3 and proto_once:repeated_proto+=1
    if value==255:wildcards[position]+=1;continue
    port=take(64+201+field);port_reads[position]+=1
    if value!=port:failed_fields[position]+=1;match=False;break
   if match:expected=1;break
   skipped+=1;row+=4
  assert cursor==count and expected==result
  assert row<=4096+4*int(n['rows'])
  edges.append(dict(id=identity,rows=n['rows'],mask=n['mask'],position=n['position'],profile=n['profile'],visited=visited,backedges=skipped,result=result,events=count,sentinel_reads=sentinel_reads,repeated_proto_reads=repeated_proto,type_port_reads=port_reads[0],proto_port_reads=port_reads[1],extra_port_reads=port_reads[2],id_port_reads=port_reads[3],type_wildcards=wildcards[0],proto_wildcards=wildcards[1],extra_wildcards=wildcards[2],id_wildcards=wildcards[3],type_mismatches=failed_fields[0],proto_mismatches=failed_fields[1],extra_mismatches=failed_fields[2],id_mismatches=failed_fields[3],raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];assert c['events']==n['events'] and c['result']==c['oracle']==n['result']
  assert int(c['calls'])==int(c['pending'])+3
  assert int(c['phase1'])==int(c['pending']) and all(c[f'phase{i}']=='0' for i in range(2,9))
  if c['quantum']=='1':assert int(c['pending'])==e['backedges']
 assert table('compiled/verdict.csv')==[{'cases':'4480','admitted':'2','errors':'0'}]
 original={int(x['quantum']):x for x in table('compiled/admission.csv')};assert set(original)=={0,1,16}
 rows=[]
 for q,x in original.items():
  log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('id_match_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(x['rc'])<0;rejection=next(line.strip() for line in log.splitlines() if 'infinite loop detected' in line or 'too complex' in line or 'too large' in line)
  lines=read(f'shape-{q}.log').splitlines();assert 'source_edge,serio_match_port.bb.10,serio_match_port.bb.1' in lines
  k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','))
  assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0)) and record==slots*8
  if q:assert record==160 and spills==14 and 'phase,1,serio_match_port.bb.1' in lines
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(2240 if q else 0)
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));assert selection['blocker']['functions']==4 and selection['per_function']['admitted']==False
 priority=[dict(function='serio_match_port',wk_run=selection['wk_run'],busybox_paths=4,cause=selection['blocker']['cause'],original_admitted=0,original_admission_gain=0,new_operations=0)]
 boundary=[dict(source_latch='serio_match_port.bb.10',source_header='serio_match_port.bb.1',condition='first mismatching compared field',resumption='read type from advanced four-byte ID record',executed_backedges=sum(e['backedges'] for e in edges),required_saved_values='advanced ID pointer; four precomputed port-field addresses; phase; generic source exit cells',private_saved_cells=14,record_bytes=160,raw=str(raw))]
 for name,data in [('measurements.csv',rows),('boundaries.csv',boundary),('native-edges.csv',edges),('cases.csv',cases),('native.csv',native),('priority.csv',priority)]:
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original-native calls; {len(cases)} compiled comparisons; {sum(int(c["events"]) for c in cases)} ordered reads; zero errors')
if __name__=='__main__':main()
