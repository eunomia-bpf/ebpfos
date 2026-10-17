#!/usr/bin/env python3
"""Reconstruct all parser effects and every conservative saved-state word."""
import argparse,csv,gzip,io,json,re,struct
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000;RESULT=0xa55a1234deadcafe;OPAQUE=0xcccc5555cccc5555;INFO=32;NAME=256

def plans():
 out=[]
 for t in range(8):
  for b in range(4):out.append((0,0,t,b))
 for m in (1,2):
  for n in (1,2,7,17,63,255):
   for t in range(8):
    for b in range(4):out.append((m,n,t,b))
 for m in (1,2):
  for t in range(4):
   for b in range(2):out.append((m,1024,t,b))
 return out

def name(p):
 m,n,t,b=p;tails=(b'',b'A',b'A.B',b'.',b'..',b'A..B.',b'\x80.\xff',bytes(65+i%26 if i%5 else 46 for i in range(257)))
 return bytes([92 if m==1 else 94])*n+tails[t]

def model(identity,p):
 mode,prefix,tail,book=p;text=name(p);nest=(0,17,0xffffffff,0x80000000)[book];deep=(17,0,0x7fffffff,0xffffffff)[book]
 image=bytearray(((n*37+identity*23)^0xa5)&255 for n in range(4096));image[NAME:NAME+len(text)+1]=text+b'\0'
 def put(off,value,width):image[off:off+width]=value.to_bytes(width,'little')
 lowest=(1<<64)-1 if book&1 else 0;put(0,lowest,8);put(8,nest,4);put(12,deep,4);put(INFO,BASE+NAME,8)
 trace=[];frames=[];coverage=Counter();words=[0]*64;words[0]=words[6]=BASE+INFO;words[5]=RESULT
 def event(off,flags,value):
  trace.extend((off,flags,value))
  if flags&256:
   width=9 if flags&1024 else (flags&255)//2;put(off,value,width)
  coverage['source_writes' if flags&256 else 'source_reads' if flags else 'backedges']+=1
 def edge(phase):
  event(phase,0,0);words[4]=phase;frames.append((len(trace)//3,words.copy(),bytes(image)));coverage[f'phase{phase}_edges']+=1
 def byte(pointer):
  off=pointer-BASE;value=image[off];event(off,2,value);coverage['character_reads']+=1;coverage[f'byte_{value:02x}']+=1;return value
 event(0,528,lowest)
 if book&1:event(0,784,OPAQUE);coverage['stack_updates']+=1
 event(8,8,nest);words[7]=nest;event(12,8,deep)
 if nest>deep:event(12,264,nest);coverage['nesting_updates']+=1
 event(INFO,528,BASE+NAME);words[8]=BASE+NAME;words[9]=BASE+INFO+32;words[10]=BASE+INFO+28
 event(INFO+28,1280,0);words[11]=byte(words[8]);words[21]=0;words[22]=words[8];words[23]=0;words[24]=words[11];words[25]=words[8]
 if words[11]==92:
  event(INFO+36,258,1);words[20]=words[8]
  while True:
   words[12]=words[20]+1;words[13]=byte(words[12]);words[23]=0;words[24]=words[13];words[25]=words[12]
   if words[13]!=92:break
   words[20]=words[12];edge(2)
 elif words[11]==94:
  while True:
   words[14]=(words[21]+1)&0xffffffff;event(INFO+32,264,words[14]);words[15]=words[22]+1;words[16]=byte(words[15]);words[23]=words[14];words[24]=words[16];words[25]=words[15]
   if words[16]!=94:break
   words[21]=words[14];words[22]=words[15];edge(1)
 words[31]=words[25];words[32]=words[23];words[30]=4
 if words[24]:
  event(INFO+28,264,1);words[26]=1;words[27]=0
  while True:
   words[33]=words[27];words[34]=words[26];value=byte(words[31]+words[33]);words[28]=words[34];words[29]=words[34]
   if value==0:
    words[19]=(words[29]*4+4)&0xffffffff;words[30]=words[19];break
   if value==46:
    words[17]=(words[34]+1)&0xffffffff;event(INFO+28,264,words[17]);words[28]=words[17];coverage['separator_updates']+=1
   words[35]=words[28];words[18]=(words[33]+1)&0xffffffff;words[26]=words[35];words[27]=words[18];edge(3)
 event(INFO+24,264,(words[30]+words[32])&0xffffffff);event(INFO+8,784,words[31])
 segments=0 if prefix==len(text) else 1+text[prefix:].count(46)
 assert int.from_bytes(image[INFO+24:INFO+28],'little')==4*segments+4+(prefix if mode==2 else 0)
 assert int.from_bytes(image[INFO+8:INFO+16],'little')==BASE+NAME+prefix
 return dict(trace=trace,image=bytes(image),frames=frames,coverage=coverage,text=text,segments=segments)

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def read(n):return gzip.decompress((a.raw/n).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(n,fields,data):
  with (a.out/n).open('w') as f:
   w=csv.writer(f,lineterminator='\n');w.writerow(fields);w.writerows(data)
 for n in ('shape.cpp','cut.h','control.cpp','reader.bpf.c','fixture.h','run.py'):assert (HERE/n).read_bytes()==gzip.decompress((a.raw/(n+'.gz')).read_bytes()),n
 assert read('native/control.rc.gz').strip()==read('compiled/control.rc.gz').strip()=='0'
 native=rows('native/cases.csv.gz');compiled=rows('compiled/cases.csv.gz');cases=plans();assert len(cases)==len(native)==432 and len(compiled)==864
 assert rows('compiled/verdict.csv.gz')==[{'cases':'864','admitted':'2','errors':'0'}]
 models=[];coverage=Counter();bytes_read=Counter()
 for identity,(p,r) in enumerate(zip(cases,native)):
  mode,prefix,tail,book=p;m=model(identity,p);models.append(m)
  wanted=dict(id=identity,mode=mode,prefix=prefix,tail=tail,book=book,name_bytes=len(m['text']),length=4*m['segments']+4+(prefix if mode==2 else 0),segments=m['segments'],carats=prefix if mode==2 else 0,qualified=mode==1,cursor=NAME+prefix,events=len(m['trace'])//3,original_updated=book&1,clone_updated=book&1)
  for k,v in wanted.items():assert int(r[k])==v,(identity,k,r[k],v)
  assert all(int(v)==0 for k,v in r.items() if k.endswith('_errors') or k=='errors')
  for k,v in m['coverage'].items():
   if k.startswith('byte_'):bytes_read[k[5:]]+=v
   else:coverage['native_'+k]+=v
  coverage['native_originals']+=1;coverage['native_events']+=len(m['trace'])//3;coverage['empty_postprefix_cases']+=len(m['text'])==prefix;coverage['high_byte_cases']+=tail==6;coverage['1024_prefix_cases']+=prefix==1024;coverage['root_cases']+=mode==1;coverage['parent_cases']+=mode==2;coverage['unprefixed_cases']+=mode==0;coverage['over_255_prefix_cases']+=prefix>255
 def binary(n,compiled_form):
  raw=gzip.decompress((a.raw/n).read_bytes());pos=0
  for q in ((1,16) if compiled_form else (0,)):
   for identity,m in enumerate(models):
    count=len(m['trace']);size=4 if compiled_form else 3;h=struct.unpack_from(f'<{size}Q',raw,pos);pos+=size*8;wanted=(identity,0,count//3);assert h==((q,)+wanted if compiled_form else wanted),(q,identity,'header')
    trace=struct.unpack_from(f'<{count}Q',raw,pos);pos+=count*8;assert list(trace)==m['trace'],(q,identity,'trace')
    image=raw[pos:pos+4096];pos+=4096;assert image==m['image'],(q,identity,'full input')
  assert pos==len(raw)
 binary('native/oracle.bin.gz',False);binary('compiled/events.bin.gz',True)
 pending_by={};pending_count=0
 for r in rows('compiled/pending.csv.gz'):
  q=int(r['quantum']);identity=int(r['id']);entry=int(r['entry']);assert q in (1,16);m=models[identity];count,words,image=m['frames'][q*entry-1]
  assert int(r['events'])==count and [int(r[f'word{i}']) for i in range(64)]==words,(q,identity,entry)
  key=(q,identity);assert entry==pending_by.get(key,0)+1;pending_by[key]=entry;pending_count+=1
 for r in compiled:
  q=int(r['quantum']);identity=int(r['id']);m=models[identity];wanted=len(m['frames'])//q
  assert q in (1,16) and int(r['events'])==len(m['trace'])//3 and int(r['result'])==0 and int(r['pending'])==wanted==pending_by.get((q,identity),0) and int(r['calls'])==wanted+3
  assert all(int(v)==0 for k,v in r.items() if k.endswith('_errors'))
  coverage[f'compiled_q{q}_pending']+=wanted;coverage[f'compiled_q{q}_events']+=len(m['trace'])//3;coverage[f'compiled_q{q}_pending_max']=max(coverage[f'compiled_q{q}_pending_max'],wanted)
 shape=read('shape-1.log.gz');assert '36,288,3,0,3,30' in shape and 'source_objects,1' in shape
 for phase,latch,header in ((1,7,7),(2,6,6),(3,12,10)):assert f'source_edge,{phase},name.bb.{latch},name.bb.{header}' in shape
 ir=read('1.ll.gz');step=ir[ir.index('define dso_local i64 @name_step'):];step=step[:step.index('\n}')+2];assert step.count('alloca ')==1 and 'llvm.lifetime.end.p0(i64 8, ptr nonnull %capture.v2)' in step and 'store ptr %capture.v2' in step
 selection=json.loads(read('selection.json.gz'));assert selection['blocker']['functions']==841 and selection['blocker']['cause'].startswith('verifier_limit:') and selection['original_admission_gain']==0 and selection['new_operations']==0
 measurements=[]
 for r in rows('compiled/admission.csv.gz'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log.gz');m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert m and int(m[2])==1000000
  if q:assert int(r['rc'])==0 and "('name_step') is safe for any args that match its prototype" in log
  else:assert int(r['rc'])!=0 and ('infinite loop' in log or '8193 jumps' in log or int(m[1])>1000000)
  measurements.append([q,r['rc'],m[1],m[2],r['instructions'],r['jit_bytes'],r['map_bytes'],432 if q else 0,coverage[f'compiled_q{q}_pending'] if q else 0])
 write('measurements.csv',['calls_per_entry','load_rc','processed','limit','bpf_slots','jit_bytes','map_bytes','comparisons','pending_returns'],measurements)
 write('native.csv',list(native[0]),([r[k] for k in native[0]] for r in native));write('cases.csv',list(compiled[0]),([r[k] for k in compiled[0]] for r in compiled));write('coverage.csv',['fact','count'],sorted(coverage.items()));write('byte-coverage.csv',['byte_hex','native_reads'],sorted(bytes_read.items()))
 meanings=['info argument','unused','unused','unused','phase:0 initial;1 parents;2 roots;3 segments;4 complete','completed void payload zero;sentinel pending','captured info pointer','initial nesting level','external_name pointer','num_carats address','num_segments address','initial name byte','root-loop next pointer','root-loop next byte','incremented parent count','parent-loop next pointer','parent-loop next byte','incremented segment count on dot','next segment byte index','four times final segment count plus four','root cursor PHI','parent count PHI','parent cursor PHI','selected postprefix carat count','selected postprefix byte','selected postprefix pointer','segment count PHI','segment byte-index PHI','segment latch count PHI','segment final count PHI','length subtotal exit PHI','postprefix-pointer PHI reload','postprefix-count PHI reload','segment-index PHI reload','segment-count PHI reload','segment-latch-count PHI reload']
 spilled={int(n):(v,t) for n,v,t in re.findall(r'^saved_word,(\d+),([^,]+),([^\n]+)',shape,re.M)}
 assert set(spilled)==set(range(6,36))
 write('saved-state.csv',['word','bytes','definition','source_spill','original_type'],([i,8,v,spilled.get(i,('',''))[0],spilled.get(i,('',''))[1]] for i,v in enumerate(meanings)))
 write('boundaries.csv',['phase','original_latch','original_header','cut','edge_copy','resume'],[[1,'.preheader / name.bb.7','.preheader / name.bb.7','after parent-count store and next-byte read;next byte is caret','word14->21;word15->22;join words23/24/25 assigned before cut','increment saved count once;write it;advance saved already-read caret pointer;read following byte'],[2,'17 / name.bb.6','17 / name.bb.6','after next-byte read;next byte is root slash','word12->20;join words23/24/25 assigned before cut','advance saved already-read root pointer;read following byte;do not repeat fully_qualified store'],[3,'41 / name.bb.12','33 / name.bb.10','after optional dot-count store and byte-index increment','word35->26;word18->27','read byte at saved postprefix base31 plus next index27;retain segment count26 and carat count32']])
 write('priority.csv',['wk_run','function','cause','overlapping_busybox_paths','original_admission_gain'],[['wk-20261013T221458Z','acpi_ns_get_internal_name_length',selection['blocker']['cause'],841,0],['wk-20261013T184705Z-busybox-worklist','acpi_ns_get_internal_name_length','verifier_limit: The sequence of # jumps is too complex.',841,0]])
 prior=a.raw.parent/'proto-acpi-name-length-20261014-03';assert 'mem_or_null' in gzip.decompress((prior/'compiled/0-verifier.log.gz').read_bytes()).decode()
 write('attempts.csv',['raw','stage','result'],[[str(a.raw.parent/'proto-acpi-name-length-20261013-preflight'),'historical source-only inspection','no compiler cut or KVM;original stack object identified'],[str(a.raw.parent/'proto-acpi-name-length-20261014-01'),'host snapshot','LLVM system header mistaken for repository-relative dependency;no compilation or KVM'],[str(a.raw.parent/'proto-acpi-name-length-20261014-02'),'selection assertion','historical cause is verifier_limit;no compilation or KVM'],[str(prior),'first KVM pair','432 native/864 compiled comparisons zero errors;uncut earlier NULL-record rejection;native branch check subsequently made explicit'],[str(a.raw.parent/'proto-acpi-name-length-20261014-04'),'host control codegen','new NULL guard made original alloca non-entry;fixed allocation moved to physical entry;no KVM'],[str(a.raw),'final separate KVM pair','432 native/864 compiled comparisons zero errors;guarded uncut loop refusal']])
 # The repaired negative control and stronger native observation change no measured source code.
 def executable(raw):
  assert raw[:6]==b'\x7fELF\x02\x01'
  offset=struct.unpack_from('<Q',raw,40)[0];size,count,names=struct.unpack_from('<HHH',raw,58)
  entries=[struct.unpack_from('<IIQQQQIIQQ',raw,offset+n*size) for n in range(count)]
  strings=raw[entries[names][4]:entries[names][4]+entries[names][5]];out={}
  for e in entries:
   name=strings[e[0]:].split(b'\0',1)[0].decode()
   if e[2]&4 or (name.startswith('.rel') and entries[e[7]][2]&4):out[name]=raw[e[4]:e[4]+e[5]]
  return out
 comparisons=[]
 for leaf in ('1.o','16.o','native.o'):
  old=executable(gzip.decompress((prior/(leaf+'.gz')).read_bytes()));new=executable(gzip.decompress((a.raw/(leaf+'.gz')).read_bytes()));assert old.keys()==new.keys()
  for section in old:assert old[section]==new[section],(leaf,section);comparisons.append([leaf,section,len(new[section]),'identical'])
 write('code-comparison.csv',['object','section','bytes','attempt03_to05'],comparisons)
 context=json.loads(read('context.json.gz'));write('context.csv',['key','value'],sorted(context.items()))
 for f in a.out.glob('*.csv'):assert f.stat().st_size<=1000000,f
 print(json.dumps(dict(originals=432,compiled_comparisons=864,pending_records=pending_count,coverage=dict(coverage),csv_bytes=sum(f.stat().st_size for f in a.out.glob('*.csv'))),sort_keys=True))
if __name__=='__main__':main()
