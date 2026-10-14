#!/usr/bin/env python3
"""Reconstruct each exchange, full final byte image and pending record."""
import argparse,csv,gzip,io,json,re,struct
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000;RESULT=0xa55a1234deadcafe;MASK=0xffffffff

def plans():
 return [(old,f,style,node) for old in (0,1,7,0x7ffffffe,0x7fffffff,0x80000000,0xbfffffff,0xc0000000,0xfffffffe,MASK) for f in (0,1,2,7,17,31) for style in (0,1,2) for node in (0,4,128)]
def staged(expected,stage,failures,style):
 old=(expected^0x80000100) if style==2 else (stage+1)*37+11
 if style==1 and stage+1==failures:old=0
 if old==expected:old^=512
 return old

def model(p):
 initial,failures,style,node=p;current=initial;image=[0xa5a5a5a5]*256;image[node//4]=initial;trace=[];frames=[];attempts=0;saturates=0;result=0;coverage=Counter()
 words=[BASE+node,0,0,0,0,RESULT,BASE+node,initial]+[0]*24
 words[9]=initial
 def event(flags,value):
  trace.extend((node,flags,value))
  if flags&256:image[node//4]=value
 event(9,initial)
 if current:
  while True:
   expected=current;desired=(expected+1)&MASK;stage=attempts;attempts+=1
   if stage<failures:
    current=staged(expected,stage,failures,style);assert current!=expected;event(1288,current)
    coverage['failed_observation_zero']+=current==0
    coverage['failed_observation_changes_sign']+=bool((expected^current)&0x80000000)
   event(2056,expected);event(4104,desired);event(8200,current);words[8]=current
   if current==expected:
    event(264,desired);current=desired;result=1;saturates=bool((expected|desired)&0x80000000)
    coverage['successful_increment_wraps']+=desired==0
    coverage['successful_increment_crosses_sign']+=bool((expected^desired)&0x80000000)
    if saturates:current=0xc0000000;event(264,current)
    break
   if not current:break
   trace.extend((1,0,0));words[9]=current;words[10]=0;words[4]=1;frames.append((len(trace)//3,words.copy()))
 assert image[node//4]==current
 return dict(result=result,final=current,trace=trace,image=image,frames=frames,attempts=attempts,saturates=saturates,coverage=coverage)

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def read(name):return gzip.decompress((a.raw/name).read_bytes()).decode()
 def rows(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,fields,data):
  with (a.out/name).open('w') as f:w=csv.writer(f,lineterminator='\n');w.writerow(fields);w.writerows(data)
 for name in ('shape.cpp','control.cpp','reader.bpf.c','fixture.h','run.py'):assert (HERE/name).read_bytes()==gzip.decompress((a.raw/(name+'.gz')).read_bytes()),name
 assert read('native/control.rc.gz').strip()==read('compiled/control.rc.gz').strip()=='0'
 native=rows('native/cases.csv.gz');compiled=rows('compiled/cases.csv.gz');cases=plans();assert len(cases)==len(native)==540 and len(compiled)==1620
 assert rows('compiled/verdict.csv.gz')==[{'cases':'1620','admitted':'3','errors':'0'}]
 models=[];coverage=Counter()
 for identity,(plan,r) in enumerate(zip(cases,native)):
  initial,failures,style,node=plan;m=model(plan);models.append(m)
  wanted=dict(id=identity,initial=initial,failures=failures,style=style,node=node,result=m['result'],final=m['final'],attempts=m['attempts'],backedges=len(m['frames']),saturates=m['saturates'],events=len(m['trace'])//3,prefix_checks=m['attempts'])
  for k,v in wanted.items():assert int(r[k])==v,(identity,k,r[k],v)
  assert all(int(v)==0 for k,v in r.items() if k.endswith('_errors') or k=='errors')
  for k,v in m['coverage'].items():coverage['native_'+k]+=v
  for k,v in [('originals',1),('true_results',m['result']),('initial_zero_exits',initial==0),('failed_zero_exits',initial!=0 and not m['result']),('saturation_stores',m['saturates']),('attempts',m['attempts']),('backedges',len(m['frames'])),('events',len(m['trace'])//3),('four_only_aligned_cases',node==4)]:coverage['native_'+k]+=v
  for flags in m['trace'][1::3]:coverage['native_staged_writes']+=flags==1288;coverage['native_source_writes']+=flags==264
 def binary(name,compiled_form):
  raw=gzip.decompress((a.raw/name).read_bytes());pos=0
  for q in ((1,2,16) if compiled_form else (0,)):
   for identity,m in enumerate(models):
    count=len(m['trace']);size=4 if compiled_form else 3;h=struct.unpack_from(f'<{size}Q',raw,pos);pos+=size*8;wanted=(identity,m['result'],count//3);assert h==((q,)+wanted if compiled_form else wanted),(q,identity,'header')
    trace=struct.unpack_from(f'<{count}Q',raw,pos);pos+=count*8;assert list(trace)==m['trace'],(q,identity,'trace')
    image=struct.unpack_from('<256I',raw,pos);pos+=1024;assert list(image)==m['image'],(q,identity,'full image')
  assert pos==len(raw)
 binary('native/oracle.bin.gz',False);binary('compiled/events.bin.gz',True)
 pending_by={};pending_count=0
 for r in rows('compiled/pending.csv.gz'):
  q=int(r['quantum']);identity=int(r['id']);entry=int(r['entry']);assert q in (1,2,16);quantum=16 if q==16 else 1;m=models[identity];count,words=m['frames'][quantum*entry-1]
  assert int(r['events'])==count and [int(r[f'word{i}']) for i in range(32)]==words,(q,identity,entry)
  key=(q,identity);assert entry==pending_by.get(key,0)+1;pending_by[key]=entry;pending_count+=1
 for r in compiled:
  q=int(r['quantum']);identity=int(r['id']);m=models[identity];quantum=16 if q==16 else 1;wanted=len(m['frames'])//quantum
  assert q in (1,2,16) and int(r['events'])==len(m['trace'])//3 and int(r['result'])==m['result'] and int(r['pending'])==wanted==pending_by.get((q,identity),0) and int(r['calls'])==wanted+3
  assert all(int(v)==0 for k,v in r.items() if k.endswith('_errors'))
  coverage[f'compiled_variant{q}_pending']+=wanted;coverage[f'compiled_variant{q}_events']+=len(m['trace'])//3;coverage[f'compiled_variant{q}_pending_max']=max(coverage[f'compiled_variant{q}_pending_max'],wanted)
 assert pending_count==sum(coverage[f'compiled_variant{q}_pending'] for q in (1,2,16))
 for q,layout in ((1,'12,96,1,0,1,6'),(2,'11,88,1,0,1,5'),(16,'11,88,1,0,1,5')):
  assert layout in read(f'shape-{q}.log.gz') and 'original_edge,1,refcount.bb.2,refcount.bb.1' in read(f'shape-{q}.log.gz')
 def body(text,name):
  m=re.search(r'^define .*@'+name+r'\(',text,re.M);assert m;part=text[m.start():];return part[:part.index('\n}')+2]
 source=body(read('scope.ll.gz'),'refcount_inc_not_zero');assert source.count('lock cmpxchgl')==1 and source.count('load volatile i32')==1 and source.count('store volatile i32')==1
 original=body(read('native.ll.gz'),'refcount_native');assert original.count('lock cmpxchgl')==1 and original.count('load volatile i32')==1 and original.count('store volatile i32')==1 and 'call void @native_' not in original
 inline=body(read('1.ll.gz'),'refcount_step');outlined=body(read('2.ll.gz'),'refcount_step');tail=body(read('2.ll.gz'),'refcount_finish')
 assert '@refcount_finish' not in inline and '@probe_write' in inline and '@refcount_finish' in outlined and '@probe_write' not in outlined
 assert 'i64 %0, i32 %1' in tail and 'add i32 %1, 1' in tail and 'or i32' in tail and 'icmp sgt i32' in tail and 'icmp ne i32 %1, 0' in tail and '@probe_write' in tail and '3221225472' in tail
 assert 'changed=1 unmapped=0' in read('existing-machine-lowering.log.gz')
 selection=json.loads(read('selection.json.gz'));assert selection['blocker']['functions']==841 and selection['blocker']['cause'].startswith('verifier_limit:') and selection['original_admission_gain']==0 and selection['new_operations']==0
 measurements=[]
 for r in rows('compiled/admission.csv.gz'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log.gz');m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert m and int(m[2])==1000000
  if q:
   assert int(r['rc'])==0 and "('refcount_step') is safe for any args that match its prototype" in log
   if q in (2,16):assert "('refcount_finish') is safe for any args that match its prototype" in log
  else:assert int(r['rc'])!=0 and 'infinite loop detected at insn 15' in log
  measurements.append([q,16 if q==16 else 1,'outlined' if q in (2,16) else 'inline',r['rc'],m[1],m[2],r['instructions'],r['jit_bytes'],r['map_bytes'],88 if q in (2,16) else 96 if q else 48,540 if q else 0,coverage[f'compiled_variant{q}_pending'] if q else 0])
 write('measurements.csv',['variant','max_steps_per_entry','tail','load_rc','processed','limit','bpf_slots','jit_bytes','map_bytes','record_bytes','comparisons','pending_returns'],measurements)
 write('native.csv',list(native[0]),([r[k] for k in native[0]] for r in native));write('cases.csv',list(compiled[0]),([r[k] for k in compiled[0]] for r in compiled));write('coverage.csv',['fact','count'],sorted(coverage.items()))
 values=['count argument;fixture scalar address','unused','unused','unused','phase:0 initial;1 retry;2 complete','Boolean result;sentinel while pending','captured count address','initial volatile i32 read zero-extended','current exchange observed i32 zero-extended','retry PHI:initial word7;cut word8 copied here','exit PHI:zero on initial/failed zero;expected on success','inline tail copy of exit PHI;absent in outlined form']
 write('saved-state.csv',['word','bytes','definition','inline','outlined'],([i,8,v,1,int(i<11)] for i,v in enumerate(values)))
 write('boundaries.csv',['phase','original_latch','header','cut','edge_copy','resume'],[[1,'10 / refcount.bb.2','.preheader / refcount.bb.1','source.edge.1 after failed exchange returned nonzero','word8->word9 before phase1/pending','expected=word9;desired=expected+1 modulo2^32;do not repeat initial volatile read']])
 write('outlining.csv',['stage','shape','meaning'],[['entry selection','retain source exit PHI in refcount.bb.3','0 for initial/failed zero;expected old for successful exchange'],['parameters','count_address:i64;selected_old:i32','fixture scalar address and source count width retained'],['region','clone refcount.bb.3 non-PHI instructions plus bb.4 and bb.5','three source blocks;one entry;no external exits except return'],['tail','if signed32(old|(old+1))<0 store0xc0000000;return old!=0','wrapping addition and volatile saturation write retained'],['return','helper zero-extends i1 to i64;caller truncates to i1','original Boolean result enters ordinary step completion'],['proof','global noinline helper with matching two-scalar BTF prototype','checker separately proves helper for arbitrary scalar arguments;private accesses check offsets']])
 write('priority.csv',['wk_run','function','cause','overlapping_busybox_paths','original_admission_gain'],[['wk-20261013T221458Z','refcount_inc_not_zero',selection['blocker']['cause'],841,0]])
 write('attempts.csv',['raw','stage','result'],[['results/proto-refcount-source-20261014-preflight','refcount_inc_not_zero and try_get_uprobe source-only extraction','same acquisition loop as earlier kobject prototype;selected new suffix-outlining question;no KVM'],['results/proto-kernel-range-20261014-preflight','do_kernel_range_flush source-only extraction','CPU alternatives and per-CPU assembly prevent treating full body as only a range callback loop;no KVM'],[str(a.raw.parent/'proto-refcount-outlined-20261014-01'),'first outlining build','getExitBlocks repeats one common exit for its different loop predecessors;assert failed before native build/KVM;use getUniqueExitBlocks'],[str(a.raw),'first complete KVM pair','540 native originals;1620 compiled comparisons;all checked events,images and saved records match']])
 context=json.loads(read('context.json.gz'));write('context.csv',['key','value'],sorted(context.items()))
 for f in a.out.glob('*.csv'):assert f.stat().st_size<=1000000,f
 print(json.dumps(dict(originals=540,compiled_comparisons=1620,pending_records=pending_count,coverage=dict(coverage),measurements=measurements,csv_bytes=sum(f.stat().st_size for f in a.out.glob('*.csv'))),sort_keys=True))
if __name__=='__main__':main()
