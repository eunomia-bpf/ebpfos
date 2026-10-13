#!/usr/bin/env python3
"""Recover alignment restarts and both helper-word continuations from native reads."""
import argparse,csv,gzip,io,json,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==1152 and len(cases)==2304
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced']==n['expected'] and n['errors']==n['input_errors']=='0'
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(n['id']) and result==int(n['result'])
  trace=[words[i:i+3] for i in range(3,len(words),3)];assert len(trace)==count==int(n['events'])
  cursor=0
  def take(off,flags):
   nonlocal cursor
   x=trace[cursor];cursor+=1;assert x[:2]==[off,flags],(identity,cursor,x,off,flags);return x[2]
  maximum=(1<<64)-1;size=int(n['size']);start=int(n['start']);nr=int(n['nr']);mask=int(n['mask']);offset=int(n['offset'])
  zero_edges=set_edges=outer=zero_reads=set_reads=attempts=alignment_moves=wraps=0;exit_oversized=0
  def scan(begin,limit,zero):
   nonlocal zero_edges,set_edges,zero_reads,set_reads
   if begin>=limit:return limit
   word_index=begin>>6;word=take(64+word_index*8,16)
   if zero:zero_reads+=1;word=word^maximum
   else:set_reads+=1
   word&=(maximum<<(begin&63))&maximum
   if word:base=begin&~63
   else:
    while True:
     word_index=(word_index+1)&maximum;base=(word_index<<6)&maximum
     if base>=limit:return limit
     word=take(64+word_index*8,16)
     if zero:zero_reads+=1;word^=maximum
     else:set_reads+=1
     if word:break
     if zero:zero_edges+=1
     else:set_edges+=1
   least=(word&-word).bit_length()-1
   return min((base+least)&maximum,limit)
  while True:
   attempts+=1;zero=scan(start,size,True)
   wraps+=zero+offset+mask>maximum
   index=(((zero+offset+mask)&maximum)&(maximum^mask))-offset;index&=maximum
   alignment_moves+=index!=zero;end=(index+nr)&maximum
   wraps+=index+nr>maximum
   if end>size:expected=end;exit_oversized=1;break
   occupied=scan(index,end,False)
   if occupied>=end:expected=index;break
   start=occupied+1;outer+=1
  assert cursor==count and expected==result and attempts==outer+1
  edges.append(dict(id=identity,kind=n['kind'],pattern=n['pattern'],size=size,start=n['start'],nr=nr,mask=mask,offset=offset,result=result,attempts=attempts,alignment_moves=alignment_moves,arithmetic_wraps=wraps,oversized_exit=exit_oversized,zero_reads=zero_reads,set_reads=set_reads,restart_backedges=outer,zero_word_backedges=zero_edges,set_word_backedges=set_edges,events=count,raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];assert c['events']==n['events'] and c['result']==c['oracle']==n['result']
  assert int(c['calls'])==int(c['pending'])+3
  assert sum(int(c[f'phase{i}']) for i in range(1,9))==int(c['pending']) and all(c[f'phase{i}']=='0' for i in range(4,9))
  if c['quantum']=='1':assert (int(c['phase1']),int(c['phase2']),int(c['phase3']))==(e['restart_backedges'],e['zero_word_backedges'],e['set_word_backedges'])
 assert table('compiled/verdict.csv')==[{'cases':'2304','admitted':'2','errors':'0'}]
 original={int(x['quantum']):x for x in table('compiled/admission.csv')};assert set(original)=={0,1,16}
 rows=[];headers=None
 for q,x in original.items():
  log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('bitmap_area_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(x['rc'])<0;rejection=next(line.strip() for line in log.splitlines() if 'infinite loop detected' in line or 'too complex' in line or 'too large' in line)
  lines=read(f'shape-{q}.log').splitlines();assert all(v in lines for v in ('inlined_calls,2','promoted_locals,0'))
  k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','))
  assert loops==3 and (remaining,cuts)==((0,3) if q else (3,0)) and record==slots*8
  if q:
   h={int(n):name for n,name in re.findall(r'^phase,(\d+),(.+)$','\n'.join(lines),re.M)};assert record==352 and spills==38
   if headers:assert headers==h
   headers=h
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(1152 if q else 0)
  rows.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),writes=0,calls=sum(int(c['calls']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,log_bytes=len(log.encode()),raw=str(raw),execution_raw=str(raw) if q else 'unrun'))
 loop_path=raw/'source-loop-analysis.log.gz'
 if not loop_path.exists():
  with tempfile.NamedTemporaryFile(suffix='.bc') as f:
   f.write(gzip.decompress((raw/'0.bc.gz').read_bytes()));f.flush();argv=['opt-18','-passes=print<loops>','-disable-output',f.name]
   run=subprocess.run(argv,capture_output=True);run.check_returncode();loop_path.write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=run.returncode,scope='retained selected unrestricted unit')).encode()+b'\n'+run.stdout+run.stderr))
 root_loops=read('source-loop-analysis.log').split("Loop info for function 'bitmap_area_step':\n",1)[1].split('Loop info for function',1)[0]
 depths={h:int(d) for d,h in re.findall(r'Loop at depth (\d+) containing: %([^,<]+)<header>',root_loops)};assert depths=={headers[1]:1,headers[2]:2,headers[3]:2}
 boundaries=[]
 for phase,key,label in [(1,'restart_backedges','restart_after_first_occupied_bit'),(2,'zero_word_backedges','continue_zero_search_after_full_word'),(3,'set_word_backedges','continue_set_search_after_empty_word')]:
  selected=[c for c in cases if c['quantum']=='1'];count=sum(int(c[f'phase{phase}']) for c in selected);assert count==sum(e[key] for e in edges)
  boundaries.append(dict(phase=phase,source_loop=label,header=headers[phase],original_loop_depth=1 if phase==1 else 2,executed_backedges=count,cases=sum(int(c[f'phase{phase}'])>0 for c in selected),raw=str(raw)))
 coverage=[]
 for label,predicate in [('basic_grid',lambda n:n['kind']=='0'),('alignment_offsets',lambda n:n['kind']=='1'),('long_bitmaps',lambda n:n['kind']=='2'),('wide_u32_request',lambda n:n['kind']=='3'),('alignment_wrap_diagnostic',lambda n:n['kind']=='4'),('empty_extent',lambda n:n['size']=='0'),('zero_length',lambda n:n['nr']=='0'),('all_ones',lambda n:n['pattern']=='1'),('alternating_bits',lambda n:n['pattern']=='2'),('large_offset',lambda n:int(n['offset'])>=0x8000000000000000),('high_bit_result',lambda n:int(n['result'])>=0x8000000000000000),('at_or_beyond_extent',lambda n:int(n['start'])>=int(n['size']))]:
  selected=[edges[int(n['id'])] for n in native if predicate(n)];assert selected
  coverage.append(dict(category=label,cases=len(selected),attempts=sum(e['attempts'] for e in selected),alignment_moves=sum(e['alignment_moves'] for e in selected),arithmetic_wraps=sum(e['arithmetic_wraps'] for e in selected),oversized_exits=sum(e['oversized_exit'] for e in selected),zero_reads=sum(e['zero_reads'] for e in selected),set_reads=sum(e['set_reads'] for e in selected),restart_backedges=sum(e['restart_backedges'] for e in selected),zero_word_backedges=sum(e['zero_word_backedges'] for e in selected),set_word_backedges=sum(e['set_word_backedges'] for e in selected),events=sum(e['events'] for e in selected),raw=str(raw)))
 assert 'tzcnt' in read('native-disassembly.log')
 assert 'P_X86_LOWER changed=2 unmapped=0' in read('landed-assembly.log')
 assert 'CTTZ_LOWERING lowered=2 ctlz=0' in read('integer-lowering.log')
 for name,data in [('measurements.csv',rows),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('cases.csv',cases),('native.csv',native)]:
  with (HERE/name).open('w',newline='') as f:
   writer=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original-native requests; {len(cases)} compiled comparisons; {sum(int(c["events"]) for c in cases)} ordered reads; zero errors')
if __name__=='__main__':main()
