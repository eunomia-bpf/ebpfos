#!/usr/bin/env python3
"""Audit original opcode lookup, every link read, input image and saved word."""
import argparse,csv,gzip,io,json,re,struct
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000;MASK=(1<<64)-1;RESULT=0xa55a1234deadcafe;OPAQUE=0xcccc5555cccc5555;SIZE=71168

def plans(metadata):
 ops=list(range(256))+list(range(0x5b00,0x5b89))+[0x5b89,0x5bff,0x100,0x5aff,0xffff];out=[]
 def add(op,n,index,order):out.append((len(out),op,n,index,order,len(out)%4))
 for op in ops:
  for n in (0,1,7):
   for index in (0,1,7,0xffffffff):add(op,n,index,0)
 selected=0
 for op in ops:
  row,cls,flags=metadata[op]
  if cls==10 or not flags&4096:continue
  for n in (2,17,31,64,255,511):
   for index in (0,1,n-1,n,n+1,0xffffffff):
    for order in (0,1):add(op,n,index,order)
  selected+=1
  if selected==4:break
 return out

def node(p,n):return 4096+(p[2]+1-n if n and p[4] else n)*128

def image(p,tables,final=False):
 identity,op,n,index,order,book=p;data=bytearray((((j*37+identity*23)^0xa5)&255) for j in range(256));data=(data*(SIZE//256+1))[:SIZE]
 for off,length in ((16,256),(272,137),(512,131*24)):data[off:off+length]=tables[off-16:off-16+length]
 def put(off,width,value):data[off:off+width]=value.to_bytes(width,'little')
 nesting=(0,17,0xffffffff,0x80000000)[book];deepest=(17,0,0x7fffffff,0xffffffff)[book]
 put(0,8,OPAQUE if final and book&1 else MASK if book&1 else 0);put(8,4,nesting);put(12,4,max(nesting,deepest) if final else deepest)
 put(4106,2,op);put(4136,8,BASE+node(p,1) if n else 0);put(4144,1,((identity*13)^0x5a)&255)
 for k in range(1,n+1):put(node(p,k)+24,8,BASE+node(p,k+1) if k<n else 0)
 return data

def model(p,metadata):
 identity,op,n,index,order,book=p;row,cls,flags=metadata[op];nesting=(0,17,0xffffffff,0x80000000)[book];deepest=(17,0,0x7fffffff,0xffffffff)[book];trace=[];frames=[];result=0;reads=0
 words=[BASE+4096,((0xa55aface^identity)<<32)|index,0,0,0,RESULT,BASE+4096,index,nesting,op]+[0]*22
 def event(off,flags,value):trace.extend((off,flags,value))
 event(0,528,MASK if book&1 else 0)
 if book&1:event(0,784,OPAQUE)
 event(8,8,nesting);event(12,8,deepest)
 if nesting>deepest:event(12,264,nesting)
 event(4106,4,op)
 if op<=255:table=16;offset=op
 elif op>>8==0x5b and op&255<137:table=272;offset=op&255;words[10]=offset
 else:table=None;offset=None
 meta=BASE+512+row*24
 if table is not None:event(table+offset,2,row);words[11]=meta;words[15]=offset;words[16]=BASE+table
 words[17]=words[21]=meta
 event(512+row*24+19,2,cls)
 if cls!=10:
  event(512+row*24+16,4,flags)
  if flags&4096:
   result=BASE+node(p,1) if n else 0;event(4136,528,result);words[12]=words[18]=words[20]=result;words[19]=index
   current=1;remaining=index
   while result and remaining:
    remaining-=1;successor=BASE+node(p,current+1) if current<n else 0
    event(node(p,current)+24,528,successor);reads+=1;words[13]=remaining;words[14]=words[20]=successor;result=successor;current+=1
    if result and remaining:
     event(1,0,0);words[18]=result;words[19]=remaining;words[4]=1;frames.append((len(trace)//3,words.copy()))
 return dict(result=result,trace=trace,frames=frames,links=reads,row=row,cls=cls,flags=flags)

def functions(data):
 # ELF64 relocatable function bytes, excluding debug paths and symbol ordering.
 assert data[:6]==b'\x7fELF\x02\x01'
 off=struct.unpack_from('<Q',data,40)[0];size,count=struct.unpack_from('<HH',data,58)
 sections=[struct.unpack_from('<IIQQQQIIQQ',data,off+i*size) for i in range(count)];out={}
 for table in sections:
  if table[1]!=2:continue
  strings=sections[table[6]];names=data[strings[4]:strings[4]+strings[5]]
  for cursor in range(table[4],table[4]+table[5],table[9]):
   name,kind,other,section,value,length=struct.unpack_from('<IBBHQQ',data,cursor)
   if kind&15!=2 or not section or section>=len(sections):continue
   label=names[name:names.index(0,name)].decode();start=sections[section][4]+value;out[label]=data[start:start+length]
 return out

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--compiled-raw',type=Path);p.add_argument('--fused-raw',type=Path);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);compiled_raw=a.compiled_raw or a.raw;fused_raw=a.fused_raw
 def read(name,root=None):return gzip.decompress(((root or a.raw)/name).read_bytes())
 def rows(name,root=None):return list(csv.DictReader(io.StringIO(read(name,root).decode())))
 def write(name,fields,data):
  with (a.out/name).open('w') as f:w=csv.writer(f,lineterminator='\n');w.writerow(fields);w.writerows(data)
 for name in ('shape.cpp','control.cpp','reader.bpf.c','fixture.h','cut.h'):assert (HERE/name).read_bytes()==read(name+'.gz',fused_raw or a.raw),name
 assert read('native/control.rc.gz').strip()==read('compiled/control.rc.gz',compiled_raw).strip()==b'0'
 if fused_raw:assert read('compiled/control.rc.gz',fused_raw).strip()==b'0'
 metadata={int(r['opcode']):(int(r['row']),int(r['class']),int(r['flags'])) for r in rows('native/metadata.csv.gz')};tables=read('native/tables.bin.gz');assert len(tables)==4080
 for op,(row,cls,flags) in metadata.items():
  expected=tables[op] if op<=255 else tables[272-16+(op&255)] if op>>8==0x5b and op&255<137 else 107
  assert row==expected and cls==tables[512-16+row*24+19] and flags==int.from_bytes(tables[512-16+row*24+16:512-16+row*24+18],'little'),op
 cases=plans(metadata);native=rows('native/cases.csv.gz');compiled=rows('compiled/cases.csv.gz',compiled_raw);assert len(cases)==len(native)==5064 and len(compiled)>=10128
 admissions=[(r,compiled_raw) for r in rows('compiled/admission.csv.gz',compiled_raw)]
 if fused_raw:
  more=rows('compiled/cases.csv.gz',fused_raw);compiled+=more;admissions.extend((r,fused_raw) for r in rows('compiled/admission.csv.gz',fused_raw));verdict=rows('compiled/verdict.csv.gz',fused_raw)[0];assert int(verdict['cases'])==len(more) and int(verdict['admitted'])*5064==len(more) and int(verdict['errors'])==0
 initial_verdict=rows('compiled/verdict.csv.gz',compiled_raw)[0];assert int(initial_verdict['admitted'])*5064==int(initial_verdict['cases']) and int(initial_verdict['errors'])==0
 assert len(compiled)==5064*sum(int(r['rc'])==0 for r,where in admissions)
 models=[];coverage=Counter()
 for plan,r in zip(cases,native):
  identity,op,n,index,order,book=plan;m=model(plan,metadata);models.append(m);wanted=dict(id=identity,opcode=op,row=m['row'],**{'class':m['cls']},flags=m['flags'],nodes=n,index=index,order=order,book=book,result=m['result'],final_deepest=max((0,17,0xffffffff,0x80000000)[book],(17,0,0x7fffffff,0xffffffff)[book]),events=len(m['trace'])//3,original_updated=book&1,clone_updated=book&1)
  for k,v in wanted.items():assert int(r[k])==v,(identity,k,r[k],v)
  assert all(int(v)==0 for k,v in r.items() if k.endswith('_errors') or k=='errors')
  for k,v in [('originals',1),('selected_arguments',m['result']!=0),('null_results',m['result']==0),('unknown_class',m['cls']==10),('known_without_arguments',m['cls']!=10 and not m['flags']&4096),('argument_bearing',m['cls']!=10 and bool(m['flags']&4096)),('maximum_indices',index==0xffffffff),('reverse_lists',order==1),('long_511_lists',n==511),('link_reads',m['links']),('backedges',len(m['frames'])),('events',len(m['trace'])//3),('stack_updates',book&1),('nesting_updates',(0,17,0xffffffff,0x80000000)[book]>(17,0,0x7fffffff,0xffffffff)[book])]:coverage['native_'+k]+=v
 def binary(name,root,compiled_form):
  data=read(name,root);stream=gzip.GzipFile(fileobj=io.BytesIO(data))
  for q in (([int(r['quantum']) for r,where in admissions if where==root and int(r['rc'])==0]) if compiled_form else (0,)):
   for identity,(plan,m) in enumerate(zip(cases,models)):
    count=len(m['trace']);size=4 if compiled_form else 3;h=struct.unpack(f'<{size}Q',stream.read(size*8));wanted=(identity,m['result'],count//3);assert h==((q,)+wanted if compiled_form else wanted),(q,identity,'header')
    actual=struct.unpack(f'<{count}Q',stream.read(count*8));assert list(actual)==m['trace'],(q,identity,'events')
    assert stream.read(SIZE)==image(plan,tables,True),(q,identity,'whole final input')
  assert stream.read()==b''
 binary('native/oracle.bin.z.gz',a.raw,False);binary('compiled/events.bin.z.gz',compiled_raw,True)
 if fused_raw:binary('compiled/events.bin.z.gz',fused_raw,True)
 pending_by={};pending_count=0
 for r in rows('compiled/pending.csv.gz',compiled_raw)+(rows('compiled/pending.csv.gz',fused_raw) if fused_raw else []):
  q=int(r['quantum']);identity=int(r['id']);entry=int(r['entry']);assert q in (1,16,17,65);quantum=q-1 if q in (17,65) else q;count,words=models[identity]['frames'][quantum*entry-1]
  assert int(r['events'])==count and [int(r[f'word{i}']) for i in range(64)]==words+[0]*32,(q,identity,entry)
  key=(q,identity);assert entry==pending_by.get(key,0)+1;pending_by[key]=entry;pending_count+=1
 for r in compiled:
  q=int(r['quantum']);identity=int(r['id']);m=models[identity];quantum=q-1 if q in (17,65) else q;wanted=len(m['frames'])//quantum
  assert q in (1,16,17,65) and int(r['result'])==m['result'] and int(r['events'])==len(m['trace'])//3 and int(r['pending'])==wanted==pending_by.get((q,identity),0) and int(r['calls'])==wanted+3
  assert all(int(v)==0 for k,v in r.items() if k.endswith('_errors'))
  coverage[f'compiled_q{q}_events']+=len(m['trace'])//3;coverage[f'compiled_q{q}_pending']+=wanted;coverage[f'compiled_q{q}_max_pending']=max(coverage[f'compiled_q{q}_max_pending'],wanted)
 assert '22,176,1,0,1,16' in read('shape-1.log.gz').decode() and 'source_objects,1' in read('shape-1.log.gz').decode()
 assert 'source_edge,1,argument.bb.10,argument.bb.10' in read('shape-1.log.gz').decode()
 selection=json.loads(read('selection.json.gz'));assert selection['blocker']['functions']==841 and selection['blocker']['cause'].startswith('verifier_limit:') and selection['new_operations']==0 and selection['original_admission_gain']==0
 measurements=[]
 for r,where in admissions:
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log.gz',where).decode();m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert m and int(m[2])==1000000
  if q and int(r['rc'])==0:assert "('argument_step') is safe for any args that match its prototype" in log
  else:assert int(r['rc'])!=0
  measurements.append([q,(q-1 if q in (17,65) else q) if q else '',('bounded_loop' if q in (17,65) else 'ordinary_calls') if q else 'uncut',r['rc'],m[1],m[2],r['instructions'],r['jit_bytes'],r['map_bytes'],176 if q else 48,5064 if int(r['rc'])==0 else 0,coverage[f'compiled_q{q}_pending'] if q else 0])
 write('measurements.csv',['variant','max_steps_per_entry','shape','load_rc','processed','limit','bpf_slots','jit_bytes','map_bytes','record_bytes','comparisons','pending_returns'],measurements)
 fields=['id','opcode','row','class','flags','nodes','index','order','book','result','events'];write('native.csv',fields,([r[k] for k in fields] for r in native))
 fields=['quantum','id','result','events','pending'];write('cases.csv',fields,([r[k] for k in fields] for r in compiled));write('coverage.csv',['fact','count'],sorted(coverage.items()))
 values=['parse-object argument','index argument;upper32 poison;capture low32','unused','unused','phase:0 initial;1 argument loop;2 complete','completed argument pointer or NULL;sentinel pending','captured parse-object pointer','captured i32 index zero-extended','prefix nesting i32','opcode i16','extended-family low-byte opcode','computed opcode-record pointer','initial argument-list head','decremented i32 index','next argument pointer','opcode index PHI i16','short/extended table pointer PHI','opcode-record pointer PHI','argument cursor PHI;word12 initially;word14 before cut','remaining index PHI;word7 initially;word13 before cut','exit pointer PHI;NULL on metadata gate;word12 on entry exit;word14 after link','cross-block reload of opcode-record PHI']
 write('saved-state.csv',['word','bytes','meaning'],([i,8,v] for i,v in enumerate(values)))
 write('boundaries.csv',['phase','original','cut','predecessor_copies','resume'],[[1,'.preheader self-edge / argument.bb.10','after decrement and next-link read;only nonNULL next with nonzero remaining','word14->word18;word13->word19;exit word20 already receives next','at bb.10 decrement saved word19,read next of saved word18;no prefix/opcode/head replay']])
 if fused_raw or any(int(r['quantum'])==17 for r,where in admissions):
  for q in (17,65):
   assert f'local_step_budget,{q-1},counter,i32_SSA_not_saved,generated_loops,1' in read(f'shape-{q}.log.gz',fused_raw).decode()
   assert '22,176,1,0,1,16' in read(f'shape-{q}.log.gz',fused_raw).decode()
 if fused_raw or any(int(r['quantum'])==17 for r,where in admissions):
  reference=functions(read('1.o.gz'));comparison=[]
  for q in (17,65):
   candidate=functions(read(f'{q}.o.gz',fused_raw))
   for name in ('probe_read','probe_write','probe_stack_event','probe_edge'):
    assert reference[name]==candidate[name],(q,name,'changed reader/provider instructions')
    comparison.append([q,name,len(reference[name]),len(candidate[name]),1])
  write('code-comparison.csv',['variant','provider','baseline_bytes','bounded_bytes','identical_instructions'],comparison)
 write('priority.csv',['wk_run','function','cause','overlapping_busybox_paths','original_admission_gain'],[['wk-20261013T221458Z','acpi_ps_get_arg',selection['blocker']['cause'],841,0]])
 write('context.csv',['key','value'],sorted(json.loads(read('context.json.gz')).items()))
 for f in a.out.glob('*.csv'):assert f.stat().st_size<=1000000,f
 print(json.dumps(dict(originals=len(native),comparisons=len(compiled),pending_records=pending_count,coverage=dict(coverage),measurements=measurements,csv_bytes=sum(f.stat().st_size for f in a.out.glob('*.csv'))),sort_keys=True))
if __name__=='__main__':main()
