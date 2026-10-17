#!/usr/bin/env python3
"""Read source histories, recover both taken back edges, and extract verdicts."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==1594 and len(cases)==3188
 histories=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['expected']==n['final_original'] and n['errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(n['id']) and result==int(n['result']) and count==int(n['reads'])
  trace=[words[i:i+3] for i in range(3,3+count*3,3)];assert len(trace)==count
  assert len(words)==3+3*count+16384+12
  pid=int(n['pid']);cursor=0;odd_reads=inner_edges=outer_edges=attempts=missing_upper=missing_lower=bit_reads=0;expected=0;roots=[];lowers=[]
  def take(off,flags):
   nonlocal cursor
   event=trace[cursor];cursor+=1;assert event[:2]==[off,flags],(identity,cursor,event,off,flags);return event[2]
  if int(n['null_list']) or pid>=1<<30:assert count==0 and result==0
  else:
   while True:
    attempts+=1;seq=take(64,8);odd=0
    while seq&1:odd+=1;seq=take(64,8)
    odd_reads+=odd;inner_edges+=max(odd-1,0)
    upper=take(64+40+8*(pid>>22),528);roots.append(upper)
    expected=0
    if not upper:missing_upper+=1
    else:
     lower=take(upper-BASE+8*((pid>>14)&255),528);lowers.append(lower)
     if not lower:missing_lower+=1
     else:
      word=take(lower-BASE+8*((pid&16383)//64),16);expected=(word>>(pid&63))&1;bit_reads+=1
    validation=take(64,8)
    if validation==seq:break
    outer_edges+=1
   assert attempts==int(n['retries'])+1 and outer_edges==int(n['retries'])
   assert odd_reads==attempts*int(n['odd'])
  assert cursor==count and result==expected
  histories.append(dict(id=identity,pid=pid,kind=n['kind'],null_list=n['null_list'],attempts=attempts,odd_reads=odd_reads,inner_backedges=inner_edges,outer_backedges=outer_edges,missing_upper=missing_upper,missing_lower=missing_lower,bit_reads=bit_reads,root_changed=int(len(set(roots))>1),lower_changed=int(len(set(lowers))>1),result=result,changed_result=n['changed_result'],reads=count,raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];h=histories[int(c['id'])]
  assert c['result']==c['oracle']==n['result'] and c['reads']==n['reads']
  assert int(c['calls'])==int(c['pending'])+3 and int(c['phase1'])+int(c['phase2'])==int(c['pending'])
  if c['quantum']=='1':assert int(c['phase1'])==h['outer_backedges'] and int(c['phase2'])==h['inner_backedges']
 assert table('compiled/verdict.csv')==[{'cases':'3188','errors':'0'}]
 rows=[]
 for x in table('compiled/admission.csv'):
  q=int(x['quantum']);log=read(f'compiled/{q}-verifier.log')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('pid_lookup_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(x['rc'])<0;rejection=next(l.strip() for l in log.splitlines() if 'infinite loop detected' in l or 'too complex' in l or 'too large' in l)
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','))
  assert loops==2 and (remaining,cuts)==((0,2) if q else (2,0))
  if q:assert (record,spills)==(160,14) and 'phase,1,trace_pid_list_is_set.bb.2' in lines and 'phase,2,trace_pid_list_is_set.bb.3' in lines
  selected=[c for c in cases if int(c['quantum'])==q]
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,saved_source_cells=spills,cuts=cuts,remaining_loops=remaining,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),reads=sum(int(c['reads']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 odd=table('compiled/permanent-odd.csv');assert len(odd)==2
 for x in odd:assert x['errors']=='0' and x['entries']=='64' and x['status']=='0' and x['phase']=='2' and x['result_untouched']=='1' and int(x['reads'])==64*int(x['quantum'])+1
 boundaries=[dict(phase=1,latch='trace_pid_list_is_set.bb.7',header='trace_pid_list_is_set.bb.2',condition='validation counter differs from sampled even counter',saved='list pointer; upper-slot address; upper2 index; lower-bit index; phase; generic exit cells',resume='read fresh sequence; reload upper and lower chunks; reset tentative result',executed_edges=sum(h['outer_backedges'] for h in histories),raw=str(raw)),dict(phase=2,latch='trace_pid_list_is_set.bb.3',header='trace_pid_list_is_set.bb.3',condition='repeated sequence read remains odd',saved='list pointer; PID-derived indices; latest counter and header PHI stores; phase',resume='retained barrier then next sequence read; no tree reads while odd',executed_edges=sum(h['inner_backedges'] for h in histories),raw=str(raw))]
 selection=json.loads(read('selection.json'));priority=[dict(function='trace_pid_list_is_set',wk_run=selection['wk_run'],busybox_paths=selection['blocker']['functions'],cause=selection['blocker']['cause'],original_admitted=0,original_admission_gain=0,new_operations=0)]
 for name,data in [('measurements.csv',rows),('boundaries.csv',boundaries),('native-histories.csv',histories),('cases.csv',cases),('native.csv',native),('permanent-odd.csv',odd),('priority.csv',priority)]:
  with (HERE/name).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} native schedules / {2*len(native)} stable original calls; {len(cases)} BPF comparisons / {sum(int(c["reads"]) for c in cases)} ordered reads; zero errors')
if __name__=='__main__':main()
