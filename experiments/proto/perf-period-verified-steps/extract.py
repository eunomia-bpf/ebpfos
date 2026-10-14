#!/usr/bin/env python3
"""Reconstruct period retries, every source effect, and each saved continuation."""
import argparse,csv,gzip,io,json,re,struct
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
MASK=(1<<64)-1;BASE=0x100000000;RESULT=0xa55a1234deadcafe

def plans():
 out=[]
 for period in (1,2,3,7,255,0x100000001,0x7fffffffffffffff,0x8000000000000000,MASK):
  for old in (0,1,2,255,0x100000000,0x7fffffffffffffff,MASK,0x8000000000000000):
   for failures in (0,1,2,7,17,31):
    for style in (0,1,2):out.append((period,old,failures,style))
 for old in (MASK,0x8000000000000000):
  for failures in (0,1,2,7,17,31):
   for style in (0,1,2):out.append((0,old,failures,style))
 return out

def staged(expected,stage,failures,style):
 if style==1 and stage+1==failures:return 0x8000000000000000|(stage+5)
 value=0x7fffffffffffffff-stage*17 if style==2 else 0x100000001+stage*37
 return value^0x100 if value==expected else value

def model(identity,p):
 period,old,failures,style=p;obj=identity%3*1344;sample=((period^0x123456789abcdef0)+identity)&MASK
 image=[0xa55aa55a11223344^(n*0x102030405) for n in range(512)]
 image[(obj+520)//8]=sample;image[(obj+528)//8]=period;image[(obj+536)//8]=old
 trace=[];frames=[];result=0;attempts=0;edges=0;overflow=0;failed_positive_nr=0
 def event(off,flags,value):
  trace.extend((off,flags,value))
  if flags&256:image[off//8]=value
 event(obj+528,16,period);event(obj+520,16,sample);event(obj+528,272,sample);event(obj+536,17,old)
 current=old
 while current<1<<63:
  expected=current;overflow+=period+expected>MASK;nr=((period+expected)&MASK)//period;desired=(expected-nr*period)&MASK;stage=attempts;attempts+=1
  if stage<failures:
   current=staged(expected,stage,failures,style);event(obj+536,1296,current);event(obj+528,1296,0xfeed123456780000^(identity<<8)^stage);event(obj+520,1296,0xbaad234567890000^(identity<<8)^stage)
  event(obj+536,2064,expected);event(obj+536,4112,desired);event(obj+536,8208,current)
  if current==expected:event(obj+536,272,desired);result=nr;break
  failed_positive_nr+=nr!=0
  if current>=1<<63:break
  event(1,0,0);edges+=1
  words=[BASE+obj,0,0,0,1,RESULT,BASE+obj,period,BASE+obj+536,old,nr,current,current,0]+[0]*10
  frames.append((len(trace)//3,words))
 return dict(image=image,trace=trace,result=result,attempts=attempts,edges=edges,frames=frames,sample=sample,object=obj,overflow=overflow,failed_positive_nr=failed_positive_nr)

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def read(name):return gzip.decompress((a.raw/name).read_bytes()).decode()
 def rows(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,fields,data):
  with (a.out/name).open('w') as f:
   w=csv.writer(f,lineterminator='\n');w.writerow(fields);w.writerows(data)
 for name in ('shape.cpp','control.cpp','reader.bpf.c','fixture.h','run.py'):assert (HERE/name).read_bytes()==gzip.decompress((a.raw/(name+'.gz')).read_bytes()),name
 assert read('native/control.rc.gz').strip()==read('compiled/control.rc.gz').strip()=='0'
 native=rows('native/cases.csv.gz');compiled=rows('compiled/cases.csv.gz');cases=plans();assert len(cases)==len(native)==1332 and len(compiled)==2664
 assert rows('compiled/verdict.csv.gz')==[{'cases':'2664','admitted':'2','errors':'0'}]
 models=[];coverage=Counter()
 for identity,(p,r) in enumerate(zip(cases,native)):
  m=model(identity,p);models.append(m);period,old,failures,style=p
  for flags in m['trace'][1::3]:
   coverage['native_staged_writes']+=flags==1296;coverage['native_source_writes']+=flags==272;coverage['native_volatile_reads']+=flags==17;coverage['native_ordinary_reads']+=flags==16
  coverage['native_successful_exchanges']+=old<1<<63 and not(failures>0 and style==1)
  wanted=dict(id=identity,period=period,old=old,sample=m['sample'],failures=failures,style=style,object=m['object'],result=m['result'],attempts=m['attempts'],backedges=m['edges'],events=len(m['trace'])//3,prefix_checks=m['attempts'])
  for k,v in wanted.items():assert int(r[k])==v,(identity,k,r[k],v)
  assert all(int(v)==0 for k,v in r.items() if k.endswith('_errors') or k=='errors')
  for k,v in [('native_originals',1),('native_attempts',m['attempts']),('native_edges',m['edges']),('native_events',len(m['trace'])//3),('initial_negative_cases',old>=1<<63),('zero_period_negative_cases',period==0),('failed_negative_exit_cases',old<1<<63 and failures>0 and style==1),('source_add_wraps',m['overflow']),('failed_attempts_nonzero_quotient',m['failed_positive_nr']),('zero_result_cases',m['result']==0),('nonzero_result_cases',m['result']!=0),('31_failure_nonnegative_cases',old<1<<63 and failures==31 and style!=1)]:coverage[k]+=v
 def binary(name,compiled_form):
  raw=gzip.decompress((a.raw/name).read_bytes());pos=0
  for q in ((1,16) if compiled_form else (0,)):
   for identity,m in enumerate(models):
    n=4 if compiled_form else 3;h=struct.unpack_from(f'<{n}Q',raw,pos);pos+=n*8
    wanted=(identity,m['result'],len(m['trace'])//3)
    assert h==((q,)+wanted if compiled_form else wanted),(q,identity,h)
    count=len(m['trace']);events=struct.unpack_from(f'<{count}Q',raw,pos);pos+=count*8;assert list(events)==m['trace'],(q,identity,'events')
    image=struct.unpack_from('<512Q',raw,pos);pos+=512*8;assert list(image)==m['image'],(q,identity,'image')
  assert pos==len(raw)
 binary('native/oracle.bin.gz',False);binary('compiled/events.bin.gz',True)
 pending_by={};pending_count=0
 for r in rows('compiled/pending.csv.gz'):
  q=int(r['quantum']);identity=int(r['id']);entry=int(r['entry']);m=models[identity];assert q in (1,16);n=q*entry;count,words=m['frames'][n-1]
  assert int(r['events'])==count and [int(r[f'word{i}']) for i in range(24)]==words,(q,identity,entry)
  key=(q,identity);assert entry==pending_by.get(key,0)+1;pending_by[key]=entry;pending_count+=1
 for r in compiled:
  q=int(r['quantum']);identity=int(r['id']);m=models[identity];wanted=m['edges']//q
  assert q in (1,16) and int(r['events'])==len(m['trace'])//3 and int(r['result'])==m['result']
  assert int(r['pending'])==wanted==pending_by.get((q,identity),0) and int(r['calls'])==wanted+3
  assert all(int(v)==0 for k,v in r.items() if k.endswith('_errors'))
  coverage[f'compiled_q{q}_pending']+=wanted;coverage[f'compiled_q{q}_events']+=len(m['trace'])//3;coverage[f'compiled_q{q}_pending_max']=max(coverage[f'compiled_q{q}_pending_max'],wanted)
 scope=read('scope.ll.gz');assert 'define dso_local i64 @perf_swevent_set_period' in scope or 'define i64 @perf_swevent_set_period' in scope
 assert 'cmpxchgq' in scope and 'lock;' not in scope and scope.count('load volatile i64')==1
 assert 'changed=1' in read('existing-machine-lowering.log.gz') and 'unmapped=0' in read('existing-machine-lowering.log.gz')
 shape=read('shape-1.log.gz');assert '14,112,1,0,1,8' in shape and 'original_edge,1,period.bb.2,period.bb.1' in shape and 'relocated_existing_operation,1' in shape
 ir=read('1.ll.gz');step=ir[ir.index('define i64 @period_step'):];step=step[:step.index('\n}')+2]
 assert 'i64 1, label %period.bb.1' in step and 'store i64 %24, ptr %state.slot21' in step and 'store i64 0, ptr %state.slot22' in step
 assert 'i32 31730' in ir or '0xf2,0x7b' in ir
 selection=json.loads(read('selection.json.gz'));assert selection['blocker']['functions']==841 and selection['blocker']['cause'].startswith('verifier_limit:') and selection['original_admission_gain']==0 and selection['new_operations']==0
 measurements=[]
 for r in rows('compiled/admission.csv.gz'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log.gz');match=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert match and int(match[2])==1000000
  if q:assert int(r['rc'])==0 and "('period_step') is safe for any args that match its prototype" in log
  else:assert int(r['rc'])!=0
  measurements.append([q,r['rc'],match[1],match[2],r['instructions'],r['jit_bytes'],r['map_bytes'],1332 if q else 0,coverage[f'compiled_q{q}_pending'] if q else 0])
 write('measurements.csv',['calls_per_entry','load_rc','processed','limit','bpf_slots','jit_bytes','map_bytes','comparisons','pending_returns'],measurements)
 write('native.csv',list(native[0]),([r[k] for k in native[0]] for r in native));write('cases.csv',list(compiled[0]),([r[k] for k in compiled[0]] for r in compiled));write('coverage.csv',['fact','count'],sorted(coverage.items()))
 write('saved-state.csv',['word','bytes','definition'],[[0,8,'event address argument'],[1,8,'unused'],[2,8,'unused'],[3,8,'unused'],[4,8,'phase:0 initial;1 retry;2 complete'],[5,8,'completed winning quotient or zero;sentinel pending'],[6,8,'capture.v1 original event address'],[7,8,'period.bb.0.v2 entry last_period;immutable across retries'],[8,8,'period.bb.0.v8 period_left address'],[9,8,'period.bb.0.v10 initial volatile counter'],[10,8,'period.bb.1.v2 quotient from latest attempted expected value'],[11,8,'period.bb.1.v7 observed counter returned by existing exchange'],[12,8,'period.bb.1.v0 retry PHI;initial word9;edge word11'],[13,8,'period.bb.3.v0 exit PHI;zero on failed-exchange branch']])
 write('boundaries.csv',['phase','original_latch','header','cut_edge','condition','edge_copy','resume','outputs'],[[1,'period.bb.2','period.bb.1','source.edge.1 -> period.bb.1','exchange failed and returned signed-nonnegative counter','word11 -> word12;reset exit word13=0;then phase1','recompute quotient using saved entry period word7 and returned counter word12;no initial reads/store repeated','winning quotient on success;zero for initial/returned negative counter;word5 only on completion']])
 write('priority.csv',['wk_run','function','cause','overlapping_busybox_paths','scope','original_admission_gain'],[['wk-20261013T221458Z','perf_swevent_set_period',selection['blocker']['cause'],841,'complete body over private storage;live perf paths/ownership/SMP unexecuted',0],['wk-20261013T184705Z-busybox-worklist','perf_swevent_set_period','verifier_limit: The sequence of # jumps is too complex.',841,'recorded shared closure;not direct trace executions',0]])
 attempts=[['proto-perf-period-20261014-preflight','focused canonical extraction','existing descriptor missing;changed=0 unmapped=1;no KVM'],['proto-perf-period-binding-20261014-preflight','existing image binding preflight','existing local_cmpxchg64 ID31730;changed=1 unmapped=0;no KVM'],['proto-perf-period-20261014-01','host transformation','failed before KVM:declaration debug metadata attached to definition'],['proto-perf-period-20261014-02','host transformation','failed before KVM:aggregate result must be scalarized before saving'],['proto-perf-period-20261014-03','host controller build','failed before KVM:unused function under Werror'],[a.raw.name,'separate native and compiled KVM','1332 originals;2664 compiled comparisons;zero errors']]
 write('attempts.csv',['raw','stage','result'],([str(a.raw.parent/n),s,r] for n,s,r in attempts))
 context=json.loads(read('context.json.gz'));write('context.csv',['key','value'],sorted(context.items()))
 for f in a.out.glob('*.csv'):assert f.stat().st_size<=1000000,f
 print(json.dumps(dict(originals=1332,compiled_comparisons=2664,pending_records=pending_count,coverage=dict(coverage),csv_bytes=sum(f.stat().st_size for f in a.out.glob('*.csv'))),sort_keys=True))
if __name__=='__main__':main()
