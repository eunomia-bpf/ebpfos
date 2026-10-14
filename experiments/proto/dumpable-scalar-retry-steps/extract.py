#!/usr/bin/env python3
"""Reconstruct every masked update, exchange and scalar retry record."""
import argparse,csv,gzip,io,json,re,struct
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
MASK=(1<<64)-1;BASE=0x100000000;RESULT=0xa55a1234deadcafe

def plans():
 out=[]
 for old in (0,1,2,3,0x100000000,0x100000003,0x7ffffffffffffffc,0x7fffffffffffffff,0x8000000000000000,0x8000000000000003,MASK^3,MASK):
  for value in (0,1,2,3,0xffffffff,0x80000000,0x7fffffff):
   for failures in (0,1,2,7,17,31):
    for style in (0,1,2):out.append((old,value,failures,style))
 return out

def staged(expected,stage,style):
 if style==2:value=(expected&~3)|((expected+1)&3)
 elif style==1:value=((~expected)&MASK&~3)|((stage+1)&3)
 else:value=0x13579bdf00000000|((stage+1)*0x100)|((stage+1)&3)
 return value^0x100000000 if value==expected else value

def model(identity,p):
 old,value,failures,style=p;obj=identity%2*2048;off=obj+1136
 image=[0xa55aa55a11223344^(n*0x102030405) for n in range(512)];image[off//8]=old
 trace=[];frames=[];attempts=0;coverage=Counter();current=old
 words=[BASE+obj,((0xd15ea5e0^identity)<<32)|value,0,0,0,RESULT]+[0]*18
 words[6]=BASE+obj;words[7]=value
 def event(flags,v):
  trace.extend((off,flags,v))
  if flags&256:image[off//8]=v
 if value<=2:
  words[8]=value;words[9]=BASE+off;event(17,old)
  while True:
   expected=current;desired=(expected&~3)|value;stage=attempts;attempts+=1
   if stage<failures:
    current=staged(expected,stage,style);assert current!=expected;event(1296,current)
    coverage['failed_observation_already_has_requested_bits']+=(current&3)==value
    coverage['failed_observation_changes_upper_bits']+=(current&~3)!=(expected&~3)
    coverage['failed_observation_changes_only_low_bits']+=(current&~3)==(expected&~3)
   event(2064,expected);event(4112,desired);event(8208,current)
   words[10 if stage==0 else 11]=current
   if stage==0:words[12]=current
   if current==expected:
    coverage['successful_no_change_writes']+=current==desired;current=desired;event(272,desired);break
   if stage:
    trace.extend((1,0,0));words[12]=current;words[4]=1;frames.append((len(trace)//3,words.copy()))
 assert image[off//8]==current
 return dict(trace=trace,image=image,result=0,attempts=attempts,frames=frames,final=current,coverage=coverage)

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def read(n):return gzip.decompress((a.raw/n).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(n,fields,data):
  with (a.out/n).open('w') as f:
   w=csv.writer(f,lineterminator='\n');w.writerow(fields);w.writerows(data)
 for n in ('shape.cpp','control.cpp','reader.bpf.c','fixture.h','run.py'):assert (HERE/n).read_bytes()==gzip.decompress((a.raw/(n+'.gz')).read_bytes()),n
 assert read('native/control.rc.gz').strip()==read('compiled/control.rc.gz').strip()=='0'
 native=rows('native/cases.csv.gz');compiled=rows('compiled/cases.csv.gz');cases=plans();assert len(cases)==len(native)==1512 and len(compiled)==3024
 assert rows('compiled/verdict.csv.gz')==[{'cases':'3024','admitted':'2','errors':'0'}]
 models=[];coverage=Counter()
 for identity,(p,r) in enumerate(zip(cases,native)):
  old,value,failures,style=p;m=model(identity,p);models.append(m)
  wanted=dict(id=identity,old=old,value=value,failures=failures,style=style,object=identity%2*2048,final=m['final'],attempts=m['attempts'],backedges=len(m['frames']),events=len(m['trace'])//3,prefix_checks=m['attempts'])
  for k,v in wanted.items():assert int(r[k])==v,(identity,k,r[k],v)
  assert all(int(v)==0 for k,v in r.items() if k.endswith('_errors') or k=='errors')
  for k,v in m['coverage'].items():coverage['native_'+k]+=v
  for k,v in [('native_originals',1),('native_valid_updates',value<=2),('native_invalid_requests',value>2),('native_attempts',m['attempts']),('native_backedges',len(m['frames'])),('native_events',len(m['trace'])//3),('native_volatile_reads',value<=2),('native_first_attempt_successes',value<=2 and failures==0),('native_first_retry_success_without_cut',value<=2 and failures==1),('native_cases_with_pending',bool(m['frames'])),('native_final_upper_bits_differ_from_initial',(m['final']&~3)!=(old&~3)),('poisoned_argument_high_word_cases',1)]:coverage[k]+=v
  for flags in m['trace'][1::3]:coverage['native_staged_writes']+=flags==1296;coverage['native_source_writes']+=flags==272
 def binary(n,compiled_form):
  raw=gzip.decompress((a.raw/n).read_bytes());pos=0
  for q in ((1,16) if compiled_form else (0,)):
   for identity,m in enumerate(models):
    count=len(m['trace']);size=4 if compiled_form else 3;h=struct.unpack_from(f'<{size}Q',raw,pos);pos+=size*8;wanted=(identity,0,count//3);assert h==((q,)+wanted if compiled_form else wanted),(q,identity,'header')
    trace=struct.unpack_from(f'<{count}Q',raw,pos);pos+=count*8;assert list(trace)==m['trace'],(q,identity,'trace')
    image=struct.unpack_from('<512Q',raw,pos);pos+=4096;assert list(image)==m['image'],(q,identity,'full image')
  assert pos==len(raw)
 binary('native/oracle.bin.gz',False);binary('compiled/events.bin.gz',True)
 pending_by={};pending_count=0
 for r in rows('compiled/pending.csv.gz'):
  q=int(r['quantum']);identity=int(r['id']);entry=int(r['entry']);assert q in (1,16);m=models[identity];count,words=m['frames'][q*entry-1]
  assert int(r['events'])==count and [int(r[f'word{i}']) for i in range(24)]==words,(q,identity,entry)
  key=(q,identity);assert entry==pending_by.get(key,0)+1;pending_by[key]=entry;pending_count+=1
 for r in compiled:
  q=int(r['quantum']);identity=int(r['id']);m=models[identity];wanted=len(m['frames'])//q
  assert q in (1,16) and int(r['events'])==len(m['trace'])//3 and int(r['result'])==0 and int(r['pending'])==wanted==pending_by.get((q,identity),0) and int(r['calls'])==wanted+3
  assert all(int(v)==0 for k,v in r.items() if k.endswith('_errors'))
  coverage[f'compiled_q{q}_pending']+=wanted;coverage[f'compiled_q{q}_events']+=len(m['trace'])//3;coverage[f'compiled_q{q}_pending_max']=max(coverage[f'compiled_q{q}_pending_max'],wanted)
 shape=read('shape-1.log.gz');assert '13,104,1,0,1,7' in shape and 'scalarized_aggregate_phis,1' in shape and 'original_edge,1,dumpable.bb.2,dumpable.bb.2' in shape
 before=read('scope.ll.gz');body=before[re.search(r'^define .*@set_dumpable\(',before,re.M).start():];body=body[:body.index('\n}')+2];assert 'phi { i8, i64 }' in body and body.count('asm sideeffect')==2 and body.count('load volatile i64')==1 and 'lock cmpxchgq' in body
 ir=read('1.ll.gz');step=ir[ir.index('define dso_local i64 @dumpable_step'):];step=step[:step.index('\n}')+2];assert 'phi {' not in step and 'dumpable.bb.2.v1 = and i64 %18, -4' in step and 'store i64 %23, ptr %state.slot18' in step
 assert 'flags_offset,1136' in read('outline-region.log.gz') and 'record_bytes,1216' in read('outline-region.log.gz') and 'changed=2 unmapped=0' in read('existing-machine-lowering.log.gz')
 selection=json.loads(read('selection.json.gz'));assert selection['blocker']['functions']==842 and selection['blocker']['cause'].startswith('loop_bound:') and selection['original_admission_gain']==0 and selection['new_operations']==0
 measurements=[]
 for r in rows('compiled/admission.csv.gz'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log.gz');m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert m and int(m[2])==1000000
  if q:assert int(r['rc'])==0 and "('dumpable_step') is safe for any args that match its prototype" in log
  else:assert int(r['rc'])!=0 and '8193 jumps' in log
  measurements.append([q,r['rc'],m[1],m[2],r['instructions'],r['jit_bytes'],r['map_bytes'],1512 if q else 0,coverage[f'compiled_q{q}_pending'] if q else 0])
 write('measurements.csv',['calls_per_entry','load_rc','processed','limit','bpf_slots','jit_bytes','map_bytes','comparisons','pending_returns'],measurements)
 write('native.csv',list(native[0]),([r[k] for k in native[0]] for r in native));write('cases.csv',list(compiled[0]),([r[k] for k in compiled[0]] for r in compiled));write('coverage.csv',['fact','count'],sorted(coverage.items()))
 values=['mm argument','requested value low32 bits;nonzero high32 poison','unused','unused','phase:0 initial;1 retry;2 complete','completed void payload zero;sentinel pending','capture.v1 mm address','capture.v4 requested i32 bit pattern zero-extended','dumpable.bb.1.v0 valid value zero-extended after source guard','dumpable.bb.1.v1 flags address','dumpable.bb.1.v8 observed word from peeled exchange','dumpable.bb.2.v5 observed word from retry exchange','dumpable.bb.2.v0 scalar retry PHI:initial word10;cut word11']
 write('saved-state.csv',['word','bytes','definition'],([i,8,v] for i,v in enumerate(values)))
 write('boundaries.csv',['phase','original_latch','header','cut','edge_copy','resume'],[[1,'.preheader / dumpable.bb.2','.preheader / dumpable.bb.2','source.edge.1 after failed retry and trailing barrier','word11->word12 before phase1/pending','expected=word12;desired=(expected&~3)|saved valid value8;no initial read or peeled exchange repeated']])
 write('priority.csv',['wk_run','function','cause','overlapping_busybox_paths','original_admission_gain'],[['wk-20261013T221458Z','set_dumpable',selection['blocker']['cause'],842,0],['wk-20261013T184705Z-busybox-worklist','set_dumpable','loop_bound: infinite loop detected at insn #',842,0]])
 write('attempts.csv',['raw','stage','result'],[[str(a.raw.parent/'proto-dumpable-scalar-20261014-preflight'),'one-body canonical extraction and existing MC','changed2/unmapped0;no KVM'],[str(a.raw),'first KVM pair with scalar aggregate projection','1512 originals;3024 compiled comparisons;zero errors;5940 pending records']])
 write('transformation.csv',['stage','shape','meaning'],[['source','one {i8,i64} retry PHI','only field1 old-word is used after the join'],['existing MC','two volatile seq_cst i64 exchanges plus reconstructed source tuples','source flags and old values retained'],['projection','two scalar PHIs created from corresponding incoming fields','edge correspondence retained;generic simplification removes unused prior flag'],['cut','one i64 retry PHI saved as word12','current-attempt success predicate remains local;no aggregate in continuation']])
 context=json.loads(read('context.json.gz'));write('context.csv',['key','value'],sorted(context.items()))
 for f in a.out.glob('*.csv'):assert f.stat().st_size<=1000000,f
 print(json.dumps(dict(originals=1512,compiled_comparisons=3024,pending_records=pending_count,coverage=dict(coverage),csv_bytes=sum(f.stat().st_size for f in a.out.glob('*.csv'))),sort_keys=True))
if __name__=='__main__':main()
