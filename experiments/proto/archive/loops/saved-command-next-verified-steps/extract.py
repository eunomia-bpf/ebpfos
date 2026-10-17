#!/usr/bin/env python3
"""Recover scan edges and the single position write from native access order."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000;POS=24;SEQ=64;SAVED=256;TABLE=SAVED+131096;MASK=(1<<64)-1

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(name,data):
  with (HERE/name).open('w') as f:
   w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==2447 and len(cases)==4894
 assert rows('compiled/verdict.csv')==[dict(cases='4894',admitted='2',errors='0')]
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced_result']==n['expected'] and n['position']==n['expected_position'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,position,count=words[:4]
  assert identity==int(n['id']) and (result,position,count)==(int(n['result']),int(n['position']),int(n['events']))
  events=[words[i:i+3] for i in range(4,len(words),3)];assert len(events)==count
  cursor=visited=backedges=0;witness=-1;value=-1
  def take(off,flags):
   nonlocal cursor
   e=events[cursor];cursor+=1;assert e[:2]==[off,flags],(identity,cursor,e,off,flags);return e[2]
  initial=take(POS,16);assert initial==int(n['initial_position'])
  count_read=int(initial==0);seq_count=take(SEQ+24,16) if count_read else int(n['count'])
  if count_read:assert n['null_seq']=='0' and seq_count==int(n['count'])
  skipped=int(initial!=0 or seq_count!=0);start=int(n['start'])+skipped
  new=take(POS,272);assert new==position==(initial+1)&MASK
  global_pointer=take(8,528);assert global_pointer==BASE+SAVED
  table=take(SAVED+131080,528);assert table==BASE+TABLE
  length=take(SAVED+131088,8);assert length==int(n['length'])
  for i in range(start,length):
   value=take(TABLE+4*i,8);visited+=1
   if value!=0xffffffff:assert result==BASE+TABLE+4*i;witness=i;break
   if i+1<length:backedges+=1
  else:assert result==0
  assert cursor==count and sum(bool(e[1]&256) for e in events)==1
  edges.append(dict(id=identity,kind=n['kind'],length=length,start=n['start'],first=start,initial_position=initial,position=position,count=n['count'],null_seq=n['null_seq'],count_read=count_read,skipped_initial=skipped,result=result,reads=count-1,writes=1,visited=visited,backedges=backedges,witness=witness,value=value,raw=str(raw)))
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];q=int(c['quantum'])
  assert c['result']==c['oracle']==n['result'] and c['position']==c['expected_position']==n['position'] and c['events']==n['events']
  assert int(c['pending'])==e['backedges']//q and int(c['calls'])==int(c['pending'])+3 and c['phase1']==c['pending']
 measured=[]
 for r in rows('compiled/admission.csv'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert r['rc']=='0' and all("('"+name+"') is safe for any args" in log for name in ('reference_step','probe_read','probe_write'))
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(r['rc'])<0;rejection=next(l for l in log.splitlines() if 'infinite loop' in l or 'too complex' in l or 'too large' in l)
  text=read(f'shape-{q}.log')
  m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',text);assert m
  cells,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0))
  if q:assert (cells,size,spills)==(17,136,11) and 'phase,1,saved_cmdlines_next.bb.4' in text
  selected=[c for c in cases if int(c['quantum'])==q]
  measured.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],map_bytes=r['map_bytes'],record_bytes=size,spills=spills,source_loops=loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q>0),independent_group=int(q==16),cases=len(selected),reads=sum(int(c['events'])-1 for c in selected),writes=len(selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 total=sum(e['backedges'] for e in edges);assert total==sum(int(c['phase1']) for c in cases if c['quantum']=='1')
 boundaries=[dict(phase=1,source_edge='saved_cmdlines_next.bb.5 -> saved_cmdlines_next.bb.4',header='saved_cmdlines_next.bb.4',executed_backedges=total,cases=sum(e['backedges']>0 for e in edges),saved_state='already incremented slot pointer %39 assigned to PHI %34; sampled end %32; original entry arguments and exit PHIs',resume='read next saved slot; never repeat position increment initial skip global/table/count reads',source_writes_before_cut=1,source_writes_on_resume=0,raw=str(raw))]
 coverage=[]
 for category,predicate in [('empty_table',lambda e:e['length']==0),('no_initial_skip',lambda e:e['skipped_initial']==0),('count_causes_skip',lambda e:e['initial_position']==0 and int(e['count'])!=0),('position_causes_skip',lambda e:e['initial_position']!=0),('position_wrap',lambda e:e['initial_position']==MASK),('signed_max_crossing',lambda e:e['initial_position']==(1<<63)-1),('null_seq',lambda e:e['null_seq']=='1'),('past_end',lambda e:e['first']>=e['length']),('missing',lambda e:e['result']==0 and e['visited']>0),('found',lambda e:e['result']!=0),('zero_pid',lambda e:e['result']!=0 and e['value']==0),('high_bit_pid',lambda e:e['result']!=0 and e['value']==0x80000000),('duplicate_first',lambda e:e['kind']=='2'),('duplicate_after_skip',lambda e:e['kind']=='3'),('1025_slots',lambda e:e['length']==1025)]:
  subset=[e for e in edges if predicate(e)];assert subset,category
  coverage.append(dict(category=category,cases=len(subset),reads=sum(e['reads'] for e in subset),writes=len(subset),backedges=sum(e['backedges'] for e in subset),found=sum(bool(e['result']) for e in subset),raw=str(raw)))
 layout=read('source-layout-reduction.log');assert all(f'layout,{name},{size}' in layout for name,size in [('seq_file',112),('saved_cmdlines_buffer',131096)])
 sel=json.loads(read('selection.json'));assert not sel['previous_measured_readmes']
 priority=[dict(function='saved_cmdlines_next',wk_run=sel['wk_run'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],original_admitted=int(sel['per_function']['admitted']),original_admission_gain=0,new_operations=0)]
 for name,data in [('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('priority.csv',priority),('native.csv',native),('cases.csv',cases)]:write(name,data)
 print(json.dumps(dict(original_native_calls=len(native),compiled_comparisons=len(cases),reads=sum(m['reads'] for m in measured),writes=sum(m['writes'] for m in measured),backedges=total,errors=0,measured=measured)))
if __name__=='__main__':main()
