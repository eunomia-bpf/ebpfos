#!/usr/bin/env python3
"""Reconstruct each exchange, full final byte image and pending record."""
import argparse,csv,gzip,io,json,re,struct
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000;RESULT=0xa55a1234deadcafe;MASK=(1<<64)-1;FAIL_MASK=0x8000000000000007

def plans():
 return [(old,f,style,node) for old in (0,8,16,128,256,65536,0x7ffffffffffffe00,0x7fffffffffffff00,0x7ffffffffffffff8,1,2,4,7,0x8000000000000000,0x8000000000000100,MASK) for f in (0,1,2,7,17,31) for style in (0,1,2,3) for node in (0,8,128)]
def staged(expected,stage,failures,style):
 old=expected^0x4000000000000100 if style==3 else ((stage+1)*256)|0x18
 if stage+1==failures and style==1:old|=1
 if stage+1==failures and style==2:old|=1<<63
 return old^0x10000 if old==expected else old

def model(p):
 initial,failures,style,node=p;current=initial;image=[0xa5a5a5a5a5a5a5a5]*256;image[node//8]=initial;trace=[];frames=[];attempts=0;acquired_high=0;result=0;coverage=Counter()
 words=[BASE+node,0,0,0,0,RESULT,BASE+node,initial]+[0]*24
 words[9]=initial
 def event(flags,value):
  trace.extend((node,flags,value))
  if flags&256:image[node//8]=value
 event(17,initial)
 if not current&FAIL_MASK:
  while True:
   expected=current;assert not expected&FAIL_MASK and expected+256<=MASK;desired=expected+256;stage=attempts;attempts+=1
   if stage<failures:
    current=staged(expected,stage,failures,style);assert current!=expected;event(1296,current)
    coverage['failed_observation_blocks']+=bool(current&FAIL_MASK)
    coverage['failed_observation_sets_high']+=bool(current>>63)
   event(2064,expected);event(4112,desired);event(8208,current);words[8]=current
   if current==expected:
    event(272,desired);current=desired;result=1;acquired_high=bool(desired>>63)
    coverage['successful_low_flags_preserved']+=(expected&255)==(desired&255) and bool(expected&255)
    break
   if current&FAIL_MASK:break
   trace.extend((1,0,0));words[9]=current;words[4]=1;frames.append((len(trace)//3,words.copy()))
 assert image[node//8]==current
 return dict(result=result,final=current,trace=trace,image=image,frames=frames,attempts=attempts,acquired_high=acquired_high,coverage=coverage)

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def read(name):return gzip.decompress((a.raw/name).read_bytes()).decode()
 def rows(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,fields,data):
  with (a.out/name).open('w') as f:w=csv.writer(f,lineterminator='\n');w.writerow(fields);w.writerows(data)
 for name in ('shape.cpp','control.cpp','reader.bpf.c','fixture.h','run.py'):assert (HERE/name).read_bytes()==gzip.decompress((a.raw/(name+'.gz')).read_bytes()),name
 assert read('native/control.rc.gz').strip()==read('compiled/control.rc.gz').strip()=='0'
 native=rows('native/cases.csv.gz');compiled=rows('compiled/cases.csv.gz');cases=plans();assert len(cases)==len(native)==1152 and len(compiled)==2304
 assert rows('compiled/verdict.csv.gz')==[{'cases':'2304','admitted':'2','errors':'0'}]
 models=[];coverage=Counter()
 for identity,(plan,r) in enumerate(zip(cases,native)):
  initial,failures,style,node=plan;m=model(plan);models.append(m)
  wanted=dict(id=identity,initial=initial,failures=failures,style=style,node=node,result=m['result'],final=m['final'],attempts=m['attempts'],backedges=len(m['frames']),acquired_high=m['acquired_high'],events=len(m['trace'])//3,prefix_checks=m['attempts'])
  for k,v in wanted.items():assert int(r[k])==v,(identity,k,r[k],v)
  assert all(int(v)==0 for k,v in r.items() if k.endswith('_errors') or k=='errors')
  for k,v in m['coverage'].items():coverage['native_'+k]+=v
  for k,v in [('originals',1),('true_results',m['result']),('initial_blocked_exits',bool(initial&FAIL_MASK)),('failed_blocked_exits',not initial&FAIL_MASK and not m['result']),('successful_high_bit_results',m['acquired_high']),('attempts',m['attempts']),('backedges',len(m['frames'])),('events',len(m['trace'])//3)]:coverage['native_'+k]+=v
  for flags in m['trace'][1::3]:coverage['native_staged_writes']+=flags==1296;coverage['native_source_writes']+=flags==272
 def binary(name,compiled_form):
  raw=gzip.decompress((a.raw/name).read_bytes());pos=0
  for q in ((1,16) if compiled_form else (0,)):
   for identity,m in enumerate(models):
    count=len(m['trace']);size=4 if compiled_form else 3;h=struct.unpack_from(f'<{size}Q',raw,pos);pos+=size*8;wanted=(identity,m['result'],count//3);assert h==((q,)+wanted if compiled_form else wanted),(q,identity,'header')
    trace=struct.unpack_from(f'<{count}Q',raw,pos);pos+=count*8;assert list(trace)==m['trace'],(q,identity,'trace')
    image=struct.unpack_from('<256Q',raw,pos);pos+=2048;assert list(image)==m['image'],(q,identity,'full image')
  assert pos==len(raw)
 binary('native/oracle.bin.gz',False);binary('compiled/events.bin.gz',True)
 pending_by={};pending_count=0
 for r in rows('compiled/pending.csv.gz'):
  q=int(r['quantum']);identity=int(r['id']);entry=int(r['entry']);assert q in (1,16);quantum=16 if q==16 else 1;m=models[identity];count,words=m['frames'][quantum*entry-1]
  assert int(r['events'])==count and [int(r[f'word{i}']) for i in range(32)]==words,(q,identity,entry)
  key=(q,identity);assert entry==pending_by.get(key,0)+1;pending_by[key]=entry;pending_count+=1
 for r in compiled:
  q=int(r['quantum']);identity=int(r['id']);m=models[identity];quantum=16 if q==16 else 1;wanted=len(m['frames'])//quantum
  assert q in (1,16) and int(r['events'])==len(m['trace'])//3 and int(r['result'])==m['result'] and int(r['pending'])==wanted==pending_by.get((q,identity),0) and int(r['calls'])==wanted+3
  assert all(int(v)==0 for k,v in r.items() if k.endswith('_errors'))
  coverage[f'compiled_variant{q}_pending']+=wanted;coverage[f'compiled_variant{q}_events']+=len(m['trace'])//3;coverage[f'compiled_variant{q}_pending_max']=max(coverage[f'compiled_variant{q}_pending_max'],wanted)
 assert pending_count==sum(coverage[f'compiled_variant{q}_pending'] for q in (1,16))
 for q in (1,16):assert '10,80,1,0,1,4' in read(f'shape-{q}.log.gz') and 'original_edge,1,rwsem.bb.2,rwsem.bb.1' in read(f'shape-{q}.log.gz')
 def body(text,name):
  m=re.search(r'^define .*@'+name+r'\(',text,re.M);assert m;part=text[m.start():];return part[:part.index('\n}')+2]
 source=body(read('scope.ll.gz'),'rwsem_count');assert source.count('lock cmpxchgq')==1 and source.count('load volatile i64')==1 and 'add nuw i64' in source and '-9223372036854775801' in source
 original=body(read('native.ll.gz'),'rwsem_native');assert original.count('lock cmpxchgq')==1 and original.count('load volatile i64')==1 and 'call void @native_' not in original
 assert '%gs:' not in source and 'preempt_schedule_thunk' not in read('scope.ll.gz') and '@init_task' not in read('scope.ll.gz')
 assert 'changed=1 unmapped=0' in read('existing-machine-lowering.log.gz')
 selection=json.loads(read('selection.json.gz'));assert int(selection['blocker']['functions'])==125 and selection['row']['cause'].startswith('loop_bound:') and selection['new_operations']==0 and selection['original_admission_gain']==0
 measurements=[]
 for r in rows('compiled/admission.csv.gz'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log.gz');m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert m and int(m[2])==1000000
  if q:assert int(r['rc'])==0 and "('rwsem_step') is safe for any args that match its prototype" in log
  else:assert int(r['rc'])!=0 and 'infinite loop detected at insn 27' in log
  measurements.append([q,r['rc'],m[1],m[2],r['instructions'],r['jit_bytes'],r['map_bytes'],80 if q else 48,1152 if q else 0,coverage[f'compiled_variant{q}_pending'] if q else 0])
 write('measurements.csv',['calls_per_entry','load_rc','processed','limit','bpf_slots','jit_bytes','map_bytes','record_bytes','comparisons','pending_returns'],measurements)
 write('native.csv',list(native[0]),([r[k] for k in native[0]] for r in native));write('cases.csv',list(compiled[0]),([r[k] for k in compiled[0]] for r in compiled));write('coverage.csv',['fact','count'],sorted(coverage.items()))
 values=['count argument;fixture scalar address','unused','unused','unused','phase:0 initial;1 retry;2 complete','0 blocked or1 acquired;sentinel while pending','captured count address','initial volatile i64 read','current exchange observed i64','retry PHI:initial word7;cut word8 copied before pending']
 write('saved-state.csv',['word','bytes','definition'],([i,8,v] for i,v in enumerate(values)))
 write('boundaries.csv',['phase','original_latch','header','cut','edge_copy','resume'],[[1,'down_read_trylock.bb.2','down_read_trylock.bb.1','failed exchange observed word has no0x8000000000000007 bits','word8->word9 before phase1/pending','expected=word9;desired=expected+256;no initial count reload;no mask applied to desired']])
 write('region.csv',['part','source_blocks','meaning'],[['selected region','bb.0 after preempt prefix;bb.1;bb.2','original volatile read/masks/add nuw/actual exchange;source success/failure exits become1/0'],['outside prefix','bb.0 before volatile read','preempt-count increment and compiler barrier;not executed in this prototype'],['outside success','bb.3','current-task read and owner-field update;still required by full caller'],['outside common suffix','bb.4;bb.5;bb.6','source result join,barrier,preempt-count decrement,possible schedule thunk and final return;not executed']])
 write('priority.csv',['wk_run','function','cause','overlapping_busybox_paths','original_admission_gain'],[[selection['wk_run'],'down_read_trylock',selection['row']['cause'],125,0]])
 write('attempts.csv',['raw','stage','result'],[['results/proto-down-read-trylock-20261014-preflight','earlier full-body inspection','four missing preemption/current-task bindings;no KVM;already cited by inode-query prototype'],[str(a.raw.parent/'proto-rwsem-count-20261014-01'),'selection guard','historical row is a different cause;stops before compiler/KVM;switch to current163005Z row'],[str(a.raw.parent/'proto-rwsem-count-20261014-02'),'region build','count forms emit;unreferenced task-global initializer graph survives DCE and breaks native link;no KVM'],[str(a.raw),'scope-pruned count-region KVM pair','1152 originals;2304 compiled comparisons;no errors;full caller remains outside scope']])
 context=json.loads(read('context.json.gz'));write('context.csv',['key','value'],sorted(context.items()))
 for f in a.out.glob('*.csv'):assert f.stat().st_size<=1000000,f
 print(json.dumps(dict(originals=1152,compiled_comparisons=2304,pending_records=pending_count,coverage=dict(coverage),measurements=measurements,csv_bytes=sum(f.stat().st_size for f in a.out.glob('*.csv'))),sort_keys=True))
if __name__=='__main__':main()
