#!/usr/bin/env python3
"""Audit clock inputs, branch decisions and every saved record; write small CSVs."""
import argparse,csv,gzip,io,json,re,struct
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
MASK=(1<<64)-1;LIMIT=160000000;SENTINEL=0xa55a1234deadcafe

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();out=a.out;out.mkdir(parents=True,exist_ok=True)
 def read(name):return gzip.decompress((a.raw/name).read_bytes()).decode()
 def rows(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,fields,data):
  with (out/name).open('w') as f:
   w=csv.writer(f,lineterminator='\n');w.writerow(fields);w.writerows(data)
 for name in ('shape.cpp','control.cpp','reader.bpf.c','fixture.h','run.py'):assert (HERE/name).read_bytes()==gzip.decompress((a.raw/(name+'.gz')).read_bytes()),name
 assert read('native/control.rc.gz').strip()==read('compiled/control.rc.gz').strip()=='0'
 native=rows('native/cases.csv.gz');compiled=rows('compiled/cases.csv.gz');assert len(native)==948 and len(compiled)==1896
 verdict=rows('compiled/verdict.csv.gz');assert verdict==[{'cases':'1896','admitted':'2','errors':'0'}]
 plans=[]
 for ticks in (0,MASK-2,0x7ffffffffffffffe,1<<63):
  for failures in (0,1,2,7,17,31):
   for mode in (0,4):plans.append((1,failures,mode,0,ticks))
 for start in (0,1,MASK-100,0x7fffffffffffffff,1<<63):
  for ticks in (0,1,MASK-2,0x7ffffffffffffffe,1<<63):
   for failures in (0,1,2,7,17,31):
    for mode in range(6):plans.append((0,failures,mode,start,ticks))
 models=[];coverage=Counter();inputs=read('native/oracle.txt.gz').splitlines();assert len(inputs)==len(plans)
 for index,(line,r,plan) in enumerate(zip(inputs,native,plans)):
  v=list(map(int,line.split()));identity,count=v[:2];samples=list(zip(v[2::2],v[3::2]));assert identity==index and count==len(samples) and len(v)==2+2*count
  hardware,failures,mode,start,ticks=plan;assert all(int(r[k])==x for k,x in [('id',index),('hardware',hardware),('failures',failures),('mode',mode),('initial_ticks',ticks)])
  if not hardware:
   wanted=[(0,ticks),(1,start)];end=(ticks+4)&MASK
   for n in range(failures+1):
    delta=(0 if mode==5 else n+1) if n<failures else (LIMIT if mode==1 else LIMIT+1 if mode==2 else MASK if mode==3 else 0 if mode==5 else LIMIT-1)
    wanted.append((2,(start+delta)&MASK))
    if delta<LIMIT:
     sample_tick=(end if n%3==0 else end-1 if n%3==1 else end-0x7fffffffffffffff) if n<failures else end+((1<<63) if mode==4 else 1)
     wanted.append((3,sample_tick&MASK))
   assert samples==wanted,(index,'scripted input differs')
  pos=0;trace=[];pending=[];polls=tick_reads=edges=wraps=0
  def get(tag):
   nonlocal pos
   assert pos<len(samples) and samples[pos][0]==tag,(index,pos,tag)
   val=samples[pos][1];pos+=1;trace.extend([tag,val]);return val
  end=(get(0)+4)&MASK;start=get(1)
  while True:
   now=get(2);polls+=1;wraps+=now<start;delta=(now-start)&MASK
   if delta>=LIMIT:reason=1;break
   current=get(3);tick_reads+=1;distance=(end-current)&MASK
   if distance>>63:reason=2;break
   trace.extend([4,1]);edges+=1;pending.append((len(trace)//2,pos))
  assert pos==len(samples)
  if hardware:
   assert int(r['returned'])==1 and int(r['steps'])>0
   for attempt,(_,value) in enumerate(s for s in samples if s[0]==3):assert value==((end if attempt<failures else end+((1<<63) if mode==4 else 1))&MASK)
  for key,value in [('initial_counter',start),('deadline',end),('samples',len(samples)),('polls',polls),('tick_reads',tick_reads),('backedges',edges),('reason',reason),('counter_wraps',wraps)]:assert int(r[key])==value,(index,key)
  assert all(int(r[k])==0 for k in ('ptrace_errors','trace_errors','provider_errors','errors'))
  models.append(dict(trace=trace,pending=pending,start=start,end=end,samples=len(samples),edges=edges,polls=polls,ticks=tick_reads,reason=reason))
  coverage['hardware_originals' if hardware else 'scripted_native_replays']+=1;coverage['original_polls' if hardware else 'scripted_polls']+=polls
  coverage['replay_inputs']+=len(samples);coverage['replay_backedges']+=edges;coverage['replay_events']+=len(trace)//2;coverage['counter_exit_streams' if reason==1 else 'tick_exit_streams']+=1
  coverage['deadline_wrap_streams']+=end<ticks;coverage['counter_wrap_streams']+=wraps>0;coverage['counter_wrap_polls']+=wraps
  coverage['short_circuit_skipped_tick_reads']+=reason==1;coverage['max_retry_streams']+=edges==31
  if not hardware:
   coverage['frozen_counter_streams']+=mode==5;coverage['exact_counter_limit_streams']+=mode==1;coverage['backward_counter_streams']+=mode==3;coverage['signed_half_range_tick_exits']+=mode==4
 pending_rows=rows('compiled/pending.csv.gz');pending_by={}
 for r in pending_rows:
  q=int(r['quantum']);identity=int(r['id']);entry=int(r['entry']);m=models[identity];assert q in (1,16)
  event_count,pos=m['pending'][q*entry-1];assert int(r['events'])==event_count
  wanted=[0,0,0,0,1,SENTINEL,m['end'],m['start']]+[0]*8
  assert [int(r[f'word{i}']) for i in range(16)]==wanted,(q,identity,entry)
  key=(q,identity);assert entry==pending_by.get(key,0)+1;pending_by[key]=entry
 for r in compiled:
  q=int(r['quantum']);identity=int(r['id']);m=models[identity];wanted=m['edges']//q
  assert q in (1,16) and int(r['hardware'])==plans[identity][0] and int(r['events'])==len(m['trace'])//2 and int(r['samples'])==m['samples']
  assert int(r['pending'])==wanted==pending_by.get((q,identity),0) and int(r['calls'])==wanted+3
  assert all(int(v)==0 for k,v in r.items() if k.endswith('_errors'))
  coverage[f'compiled_q{q}_pending']+=wanted;coverage[f'compiled_q{q}_events']+=len(m['trace'])//2
  coverage[f'compiled_q{q}_pending_max']=max(coverage[f'compiled_q{q}_pending_max'],wanted)
 shape=read('shape-1.log.gz');assert '8,64,1,0,1,2' in shape and 'original_edge,1,delay.bb.2,delay.bb.1' in shape
 ir=read('1.ll.gz');step=ir[ir.index('define i64 @delay_step'):];step=step[:step.index('\n}')+2]
 assert 'i64 1, label %delay.bb.1' in step and 'store i64 %delay.bb.0.v1, ptr %state.slot6' in step and 'store i64 %delay.bb.0.v6, ptr %state.slot7' in step
 assert 'sub i64 %delay.bb.1.v5, %2' in step and 'icmp ult i64 %delay.bb.1.v6, 160000000' in step and 'icmp sgt i64 %delay.bb.2.v1, -1' in step
 scope=read('scope.ll.gz');assert scope.count('asm sideeffect "rdtsc"')==2 and scope.count('load volatile i64, ptr @jiffies')==2 and re.search(r'icmp ult i64 %\d+, 160000000',scope)
 disasm=read('native-disassembly.log.gz');assert disasm.count('\trdtsc')==2 and disasm.count('\tpause')==2
 for label in ('delay_tick_entry_site','delay_tick_poll_site','delay_tsc_entry_site','delay_tsc_poll_site','delay_edge_site'):assert f'<{label}>:' in disasm
 data=[]
 for r in rows('compiled/admission.csv.gz'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log.gz');match=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert match and int(match[2])==1000000
  if q:assert int(r['rc'])==0 and "('delay_step') is safe for any args that match its prototype" in log
  else:assert int(r['rc'])==-22 and 'infinite loop detected at insn 18' in log
  data.append([q,r['rc'],match[1],match[2],r['instructions'],r['jit_bytes'],r['map_bytes'],948 if q else 0,coverage[f'compiled_q{q}_pending'] if q else 0])
 write('measurements.csv',['calls_per_entry','load_rc','processed','limit','bpf_slots','jit_bytes','map_bytes','comparisons','pending_returns'],data)
 write('native.csv',list(native[0]),([r[k] for k in native[0]] for r in native))
 write('cases.csv',list(compiled[0]),([r[k] for k in compiled[0]] for r in compiled))
 write('coverage.csv',['fact','count'],sorted(coverage.items()))
 write('saved-state.csv',['word','bytes','definition','used_on_resume'],[[0,8,'unused',0],[1,8,'unused',0],[2,8,'unused',0],[3,8,'unused',0],[4,8,'phase:0 initial;1 retry;2 complete',1],[5,8,'completion payload0;sentinel while pending',0],[6,8,'delay.bb.0.v1 = initial volatile ticks +4 modulo2^64',1],[7,8,'delay.bb.0.v6 = initial RDTSC high32|low32',1]])
 write('boundaries.csv',['phase','source_latch','header','cut_edge','condition','saved_words','resume'],[[1,'delay.bb.2 / original16','delay.bb.1 / original8','source.edge.1 -> delay.bb.1','unsigned counter delta <160000000 and signed(deadline-current_ticks)>=0','6=wrapped deadline;7=initial counter;4=1','PAUSE;fresh counter;conditional fresh ticks;never repeat entry reads']])
 write('priority.csv',['wk_run','function','cause','overlapping_busybox_paths','scope','original_admission_gain'],[['wk-20261013T221458Z','delay_with_tsc','loop_bound: infinite loop detected at insn #',841,'complete CPU control flow;clock input providers in BPF',0],['wk-20261013T184705Z-busybox-worklist','delay_with_tsc','loop_bound: infinite loop detected at insn #',841,'recorded shared closure;not direct trace executions',0]])
 first=a.raw.parent/'proto-delay-tsc-20261014-01';assert 'multiple definition' in gzip.decompress((first/'failure.log.gz').read_bytes()).decode()
 def code(data):
  off=struct.unpack_from('<Q',data,40)[0];size,n=struct.unpack_from('<HH',data,58);sections=[struct.unpack_from('<IIQQQQIIQQ',data,off+i*size) for i in range(n)];return [data[r[4]:r[4]+r[5]] for r in sections if r[2]&4]
 for name in ('0.o.gz','1.o.gz','16.o.gz','native.o.gz'):assert code(gzip.decompress((first/name).read_bytes()))==code(gzip.decompress((a.raw/name).read_bytes()))
 write('attempts.csv',['raw','stage','result'],[[str(a.raw.parent/'proto-delay-tsc-20261014-preflight'),'one-function canonical extraction','success;no KVM'],[str(first),'host controller link','failed:five label symbols defined instead of extern;no KVM;executable sections unchanged'],[str(a.raw),'separate native and compiled KVM','48 original captures;948 native replays;1896 compiled comparisons;zero errors']])
 context=json.loads(read('context.json.gz'));write('context.csv',['key','value'],sorted(context.items()))
 for f in out.glob('*.csv'):assert f.stat().st_size<=1000000,f
 print(json.dumps(dict(canonical_originals=48,native_replay_streams=948,compiled_comparisons=1896,pending_records=len(pending_rows),coverage=dict(coverage),csv_bytes=sum(f.stat().st_size for f in out.glob('*.csv'))),sort_keys=True))
if __name__=='__main__':main()
