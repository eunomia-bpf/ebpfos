#!/usr/bin/env python3
"""Audit source UTF conversion, table bounds, full memory and outer saved state."""
import argparse,csv,gzip,io,json,re,struct
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=1<<32;TABLE=64;INPUT=512;OUTPUT=2048;OUTPUT_BYTES=1032;INPUT_BYTES=3144;SENTINEL=0xa55a1234deadcafe
MASK=(1<<32)-1

def packed_stream(path):return gzip.GzipFile(fileobj=io.BytesIO(gzip.decompress(path.read_bytes())))
def sections(data):
 offset=struct.unpack_from('<Q',data,40)[0];size,count,strings=struct.unpack_from('<HHH',data,58);headers=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*size) for i in range(count)];ss=data[headers[strings][4]:headers[strings][4]+headers[strings][5]]
 return {ss[h[0]:ss.index(0,h[0])].decode():data[h[4]:h[4]+h[5]] for h in headers if h[1]!=8}
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--before',type=Path);a=p.parse_args();raw=a.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def rows(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(name,rs):
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rs[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rs)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==1976 and len(cases)==5928
 assert rows('compiled/verdict.csv')==[dict(cases='5928',admitted='3',errors='0')]
 source=read('source.ll');table_line=next(l for l in source.splitlines() if l.startswith('@utf8_table ='))
 values=[tuple(map(int,v)) for v in re.findall(r'\{ i32 (\d+), i32 (\d+), i32 (\d+), i64 (\d+), i64 (\d+) \}',table_line)];assert len(values)==6
 table_image=b''.join(struct.pack('<III4xQQ',*v) for v in values)+bytes(32)
 initial={}
 with packed_stream(raw/'native/initial.bin.z.gz') as stream:
  for n in native:
   ident=struct.unpack('<Q',stream.read(8))[0];assert ident==int(n['id']);image=stream.read(INPUT_BYTES);assert len(image)==INPUT_BYTES and image[TABLE:TABLE+224]==table_image and image[OUTPUT:OUTPUT+OUTPUT_BYTES]==b'\xa5'*OUTPUT_BYTES;initial[ident]=image
  assert not stream.read(1)
 sequences={};traces={};filtered={};snapshots={};images={};edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert n['result']==n['traced_result']==n['expected'] and all(n[k]=='0' for k in ('errors','input_errors','output_errors'))
  words=list(map(int,line.split()));ident,result,count=words[:3];assert ident==int(n['id']) and (result,count)==(int(n['result']),int(n['events']))
  output=bytes(words[3:3+OUTPUT_BYTES]);actual=[tuple(words[i:i+3]) for i in range(3+OUTPUT_BYTES,len(words),3)];assert len(actual)==count
  memory=bytearray(initial[ident]);all_events=[];short_events=[];sequence=[];state=[0]*128
  remaining=int(n['inlen']);available=int(n['maxout']);endian=int(n['endian']);ip=BASE+INPUT;op=BASE+OUTPUT
  state[:11]=[0 if n['null_input']=='1' else ip,remaining&MASK,endian,0 if n['null_output']=='1' else op,0,SENTINEL,0 if n['null_input']=='1' else ip,remaining&MASK,endian,0 if n['null_output']=='1' else op,available&MASK]
  state[46]=state[9];characters=pairs=low=invalid_high=peeks=index=0;reason='guard'
  def event(off,flags,value):
   ev=(off,flags,value);all_events.append(ev)
   if not TABLE<=off<TABLE+224:short_events.append(ev)
  def unit(pointer):
   off=pointer-BASE;assert INPUT<=off<OUTPUT-1 and off%2==0
   v=int.from_bytes(memory[off:off+2],'little');event(off,4,v);return ((v&255)<<8)|(v>>8) if endian==2 else v
  def snapshot(phase):
   state[4]=phase;key=(ident,len(short_events));assert key not in snapshots;snapshots[key]=(tuple(state),bytes(memory))
  def ignored():
   state[31:33]=[state[15],state[14]];state[29:31]=[state[32],state[31]];state[46]=state[48]
   if remaining>0:sequence.append(2);snapshot(2)
  if remaining>0 and available>0:
   state[11]=int(endian==2);state[25:31]=[op,available&MASK,ip,remaining&MASK,ip,remaining&MASK]
  outer=True
  while remaining>0 and available>0:
   if outer:
    state[47:49]=[state[26],state[25]];state[29:31]=[state[27],state[28]]
   state[49:51]=[state[30],state[29]];state[46]=state[48]
   u=unit(ip);state[12:14]=[u,u]
   if not u:reason='nul';break
   next_ip=ip+2;next_count=remaining-1;state[14:16]=[next_ip,next_count&MASK];state[39:42]=[state[12],state[14],state[15]];ip=next_ip;remaining=next_count;index+=1
   if u>127:state[33:36]=[state[15],state[14],state[13]]
   if 0xd800<=u<=0xdfff:
    state[31:33]=[state[15],state[14]]
    if u>=0xdc00:
     low+=1;ignored();outer=False
     if remaining<=0:reason='ignored_input_end';break
     continue
    if remaining<=0:reason='incomplete_pair';break
    v=unit(ip);state[16]=v;peeks+=1
    if not 0xdc00<=v<=0xdfff:
     invalid_high+=1;ignored();outer=False;continue
    u=0x10000+((u-0xd800)<<10)+(v-0xdc00);ip+=2;remaining-=1;index+=1;pairs+=1;state[17:20]=[u,ip,remaining&MASK]
    state[33:36]=[state[19],state[18],state[17]]
   elif u>127:state[33:36]=[state[15],state[14],state[13]]
   encoded=chr(u).encode('utf-8');width=len(encoded)
   if u>127:
    state[51:53]=[state[34],state[33]];overflow=True
    for ti in range(min(available,6)):
     mask=values[ti][3];event(TABLE+32*ti+16,16,mask)
     if mask>=u:overflow=False;break
     if ti<min(available,6)-1:sequence.append(3)
    if overflow:state[20]=(-75)&MASK;reason='output_overflow';break
    event(TABLE+32*ti+8,8,values[ti][2]);event(TABLE+32*ti+4,8,values[ti][1]);assert ti+1==width and values[ti][2]==6*(width-1)
    state[20]=width
   else:state[39:42]=[state[12],state[14],state[15]]
   assert width<=available
   for j,byte in enumerate(encoded):
    off=op-BASE+j;assert OUTPUT<=off<OUTPUT+OUTPUT_BYTES;memory[off]=byte;event(off,258,byte)
    if j>=1 and j+1<width:sequence.append(4)
   if u>127:
    state[36:39]=[state[52],state[51],state[20]];state[21:23]=[op+width,(available-width)&MASK];state[42:46]=[state[36],state[37],state[22],state[21]]
   else:
    state[23:25]=[op+1,(available-1)&MASK];state[42:46]=[state[41],state[40],state[24],state[23]]
   op+=width;available-=width;characters+=1
   state[25:29]=[state[45],state[44],state[43],state[42]];state[46]=state[45]
   if remaining>0 and available>0:sequence.append(1);snapshot(1)
   else:reason='capacity_end' if available<=0 else 'input_end'
   outer=True
  assert all_events==actual,(ident,'native source history')
  assert memory[OUTPUT:OUTPUT+OUTPUT_BYTES]==output and op-(BASE+OUTPUT)==result
  traces[ident]=all_events;filtered[ident]=short_events;images[ident]=bytes(memory);sequences[ident]=sequence;phase=Counter(sequence)
  edges.append(dict(id=ident,kind=n['kind'],endian=endian,inlen=n['inlen'],maxout=n['maxout'],units=n['units'],null_input=n['null_input'],null_output=n['null_output'],result=result,source_reads=sum(not e[1]&256 for e in actual),writes=sum(bool(e[1]&256) for e in actual),retained_reads=sum(not e[1]&256 for e in short_events),characters=characters,consumed_units=index,pairs=pairs,low_ignored=low,invalid_high=invalid_high,pair_peeks=peeks,phase1=phase[1],phase2=phase[2],phase3=phase[3],phase4=phase[4],reason=reason,errors=0,raw=str(raw)))
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  ident=int(c['id']);q=int(c['variant']);trace=traces[ident] if q==1 else filtered[ident];seq=sequences[ident] if q==1 else [p for p in sequences[ident] if p<=2];phase=Counter(seq)
  assert int(c['events'])==len(trace) and c['result']==c['oracle']==native[ident]['result']
  assert int(c['pending'])==len(seq) and int(c['calls'])==len(seq)+3
  assert [int(c[f'phase{i}']) for i in range(1,5)]==[phase[i] for i in range(1,5)]
 seen=set();event_counts=Counter()
 with packed_stream(raw/'compiled/histories.bin.z.gz') as stream:
  while h:=stream.read(24):
   q,ident,count=struct.unpack('<3Q',h);assert q in (1,2,3) and (q,ident) not in seen;trace=traces[ident] if q==1 else filtered[ident];assert len(trace)==count
   assert stream.read(count*24)==b''.join(struct.pack('<3Q',*e) for e in trace) and stream.read(INPUT_BYTES)==images[ident];seen.add((q,ident));event_counts[q]+=count
 assert seen=={(q,i) for q in (1,2,3) for i in range(len(native))}
 seen_snapshots=set()
 with packed_stream(raw/'compiled/pending.bin.z.gz') as stream:
  while h:=stream.read(24):
   q,ident,count=struct.unpack('<3Q',h);assert q==3 and (ident,count) not in seen_snapshots
   frame=struct.unpack('<128Q',stream.read(1024));image=stream.read(INPUT_BYTES);expected,expected_image=snapshots[ident,count]
   assert frame==expected,(ident,count,[(i,x,y) for i,(x,y) in enumerate(zip(frame,expected)) if x!=y])
   assert image==expected_image;seen_snapshots.add((ident,count))
 assert seen_snapshots==set(snapshots)
 measured=[];saved=[];boundaries=[];bounds=[]
 for row in rows('compiled/admission.csv'):
  q=int(row['variant']);log=read(f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert row['rc']=='0' and all("('"+name+"') is safe for any args" in log for name in ('reference_step','probe_read','probe_write','write_byte'))
   if q==3:assert "('character_complete') is safe for any args" in log
   rejection=''
  else:assert int(row['rc'])<0;rejection=next(l.strip() for l in log.splitlines() if 'too complex' in l or 'infinite loop' in l)
  text=read(f'shape-{q}.log');m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',text);cells,size,loops,remaining,cuts,spills=map(int,m.groups());assert (cells,loops,remaining,cuts)=={0:(6,4,4,0),1:(68,4,0,4),2:(66,2,0,2),3:(53,2,0,2)}[q]
  selected=[c for c in cases if int(c['variant'])==q]
  measured.append(dict(variant=q,load_rc=row['rc'],processed=work,limit=limit,total_states=total,peak_states=peak,BPF_slots=row['instructions'],JIT_bytes=row['jit_bytes'],map_bytes=row['map_bytes'],record_words=cells,record_bytes=size,spills=spills,remaining_loops=remaining,cuts=cuts,cases=len(selected),events=sum(int(c['events']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),independent_character=int(q==3),errors=0,rejection=rejection,raw=str(raw)))
  if q>=2:
   bs=re.findall(r'^source_maximum,([^,\n]+),(\d+)$',text,re.M);assert bs==[('utf32_to_utf8.bb.4','6'),('utf32_to_utf8.bb.6','3')]
   bounds.extend(dict(variant=q,header=h,maximum_trip_count=n,bound_kind='LLVM scalar evolution upper bound, not exact trip count',remaining_loop=0,raw=str(raw)) for h,n in bs)
  if not q:continue
  ir=read(f'{q}.ll');start=re.search(r'^define [^\n]*@reference_step\(',ir,re.M).start();body=ir[start:ir.index('\n}',start)];fields={name:int(i) for name,i in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M));pre=text.split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];original=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
  def origin(v):
   if not v.startswith('%'):return v
   e=defs[v];cast=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',e)
   if cast:return origin(cast[1])
   reload=re.match(r'load i64, ptr (%state\.slot\w*)',e)
   return 'reload word '+str(fields[reload[1]]) if reload else v
  stores={i:set() for i in range(cells)}
  for v,f in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[f]].add(origin(v))
  saved.extend(dict(variant=q,word=i,byte_offset=i*8,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+original.get(v,'') for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(cells))
  for match in re.finditer(r'^(pending\w*):([^\n]*)\n((?:  [^\n]*\n)*)',body,re.M):
   phase=re.search(r'store i64 (\d+), ptr '+re.escape(next(f for f,i in fields.items() if i==4)),match[3])[1];pred=re.search(r'%([\w.]+)',match[2])[1];block=body.split(pred+':',1)[1].split('\n\n',1)[0];assignments=[str(fields[f])+' <- '+origin(v) for v,f in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',block)]
   boundaries.append(dict(variant=q,phase=phase,cut_predecessor=pred,resume_header=dict(re.findall(r'^phase,(\d+),(.+)$',text,re.M))[phase],assignments=';'.join(assignments),pending=sum(int(c['phase'+phase]) for c in selected),raw=str(raw)))
 write('measurements.csv',measured);write('native.csv',native);write('native-edges.csv',edges);write('cases.csv',cases);write('saved-state.csv',saved);write('boundaries.csv',boundaries);write('bounds.csv',bounds)
 write('table.csv',[dict(row=i,cmask=v[0],cval=v[1],shift=v[2],lmask=v[3],lval=v[4],raw=str(raw)) for i,v in enumerate(values+[(0,0,0,0,0)])])
 write('coverage.csv',[dict(category=label,original_cases=len(es),compiled_comparisons=3*len(es),source_reads=sum(e['source_reads'] for e in es),writes=sum(e['writes'] for e in es),outer_cuts=sum(e['phase1']+e['phase2'] for e in es),errors=0) for label,pred in [('guard',lambda e:e['reason']=='guard'),('nul',lambda e:e['reason']=='nul'),('output_overflow',lambda e:e['reason']=='output_overflow'),('incomplete_pair',lambda e:e['reason']=='incomplete_pair'),('ignored_low',lambda e:e['low_ignored']>0),('invalid_high',lambda e:e['invalid_high']>0),('valid_pair',lambda e:e['pairs']>0),('big_endian',lambda e:e['endian']==2),('257_units',lambda e:e['units']=='257'),('large_input_count',lambda e:e['inlen']=='2147483647'),('large_output_count',lambda e:e['maxout']=='2147483647')] if (es:=[e for e in edges if pred(e)])])
 selection=json.loads(read('selection.json'));write('priority.csv',[dict(function='utf16s_to_utf8s',wk_run=selection['wk_run'],paths=selection['row']['paths_blocked'],cause=selection['row']['cause'],original_admission_gain=0,new_operations=0)])
 write('audit.csv',[dict(original_cases=len(native),compiled_comparisons=len(cases),generic_events=event_counts[1],expanded_inline_events=event_counts[2],expanded_separate_events=event_counts[3],pending_records=len(snapshots),words_per_pending_record=128,bytes_per_pending_input=INPUT_BYTES,all_separate_pending_words_checked=1,errors=0,raw=str(raw))])
 if a.before:
  code=[]
  for q in range(4):
   before=sections(gzip.decompress((a.before/(str(q)+'.o.gz')).read_bytes()));after=sections(gzip.decompress((raw/(str(q)+'.o.gz')).read_bytes()))
   for section in ('.text','syscall'):assert before[section]==after[section];code.append(dict(variant=q,section=section,bytes=len(after[section]),identical=1,before=str(a.before),after=str(raw)))
  for name in ('cases.csv','oracle.txt'):
   assert gzip.decompress((a.before/('native/'+name+'.gz')).read_bytes())==gzip.decompress((raw/('native/'+name+'.gz')).read_bytes())
  assert gzip.decompress((a.before/'compiled/cases.csv.gz').read_bytes())==read('compiled/cases.csv').encode()
  for name in ('histories.bin.z','pending.bin.z'):
   with packed_stream(a.before/('compiled/'+name+'.gz')) as old,packed_stream(raw/('compiled/'+name+'.gz')) as new:
    while block:=old.read(1<<20):assert new.read(len(block))==block
    assert not new.read(1)
  write('code-comparison.csv',code)
 write('attempts.csv',[dict(raw='results/proto-utf16-character-20261014-preflight/',result='C++ debug name needs Twine materialization;no guest'),dict(raw='results/proto-utf16-character-20261014-preflight-02/',result='Successful source maximum bounds6/3 and code emission;no guest'),dict(raw='results/proto-utf16-character-20261014-01/',result='Separate native/BPF KVM passes1976 originals/5928 comparisons;unnamed SSA'),dict(raw=str(raw),result='Stable SSA names for exact state handoff;same BPF code and outputs;all128 words of separate-helper pending state audited')])
 print(json.dumps(dict(native=len(native),compiled=len(cases),events=dict(event_counts),pending_full_records=len(snapshots),errors=0,measurements=measured),indent=2))
if __name__=='__main__':main()
