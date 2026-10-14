#!/usr/bin/env python3
"""Audit original reads, inlined/outlined literal comparisons and saved state."""
import argparse,csv,gzip,io,json,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=1<<32;QUERY=4096;SENTINEL=0xa55a1234deadcafe
NAMES=['bool_names','common_set_sb_flag','common_clear_sb_flag']
def sections(data):
 offset=struct.unpack_from('<Q',data,40)[0];size,count,strings=struct.unpack_from('<HHH',data,58);headers=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*size) for i in range(count)];string_data=data[headers[strings][4]:headers[strings][4]+headers[strings][5]]
 def name(i):return string_data[i:string_data.index(0,i)].decode()
 return {name(h[0]):data[h[4]:h[4]+h[5]] for h in headers if h[1]!=8}
def btf_linkage(data):
 btf=sections(data)['.BTF'];_,_,_,header,to,tl,so,sl=struct.unpack_from('<HBBIIIII',btf);strings=btf[header+so:header+so+sl];i=header+to;found={}
 while i<header+to+tl:
  no,info,ty=struct.unpack_from('<III',btf,i);kind=info>>24&31;v=info&65535;extra={1:4,2:0,3:12,4:v*12,5:v*12,6:v*8,7:0,8:0,9:0,10:0,11:0,12:0,13:v*8,14:4,15:v*12,16:0,17:4,18:0,19:v*12}[kind]
  if kind==12:found[strings[no:strings.index(0,no)].decode()]=v
  i+=12+extra
 return found
def symbol_visibility(data,name):
 sections_by_name=sections(data);symbols=sections_by_name['.symtab'];strings=sections_by_name['.strtab']
 for no,info,other,section,value,size in struct.iter_unpack('<IBBHQQ',symbols):
  if strings[no:strings.index(0,no)].decode()==name:return other&3
 raise AssertionError('Missing symbol '+name)
def packed_stream(path):return gzip.GzipFile(fileobj=io.BytesIO(gzip.decompress(path.read_bytes())))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--before',type=Path);p.add_argument('--plain-raw',type=Path);args=p.parse_args();raw=args.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,rows):
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(label+'/control.rc').strip()=='0' for label in ('native','compiled'))
 literal=gzip.decompress((raw/'literals.bin.gz').read_bytes());header=struct.unpack_from('<11Q',literal);assert header[:2]==(0x4c49544552414c31,3);image=literal[88:];assert len(image)==8192
 tables=[header[2+i*3:5+i*3] for i in range(3)];assert [(r,m) for _,r,m in tables]==[(6,6),(5,9),(4,11)]
 def u64(off):return struct.unpack_from('<Q',image,off)[0]
 def cstring(off):return image[off:image.index(0,off)]
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==2184 and len(cases)==8736
 inputs={};pending={};query_traces={};all_traces={};native_rows=[]
 source=io.BytesIO(gzip.decompress((raw/'native/oracle.bin.gz').read_bytes()))
 for n in native:
  ident=int(n['id']);tid=int(n['table']);kind=int(n['kind']);query=bytes.fromhex(n['query_hex']);fallback=int(n['fallback']);tableoff,rows,maximum=tables[tid]
  initial=bytearray(image);initial[QUERY:]=b'\xa5'*(8192-QUERY);initial[QUERY:QUERY+len(query)+1]=query+b'\0';inputs[ident]=bytes(initial)
  state=[0]*128;state[:9]=[BASE+tableoff,BASE+QUERY,fallback,0,0,SENTINEL,BASE+tableoff,BASE+QUERY,fallback]
  events=[];query_events=[];row_edges=string_edges=0;selected=-1;name=0;result=fallback
  def event(off,flags,value):events.extend((off,flags,value))
  def snapshot(phase):
   state[4]=phase;pending[ident,len(events)//3]=tuple(state)
  for row in range(rows+1):
   rowoff=tableoff+16*row;name=u64(rowoff);event(rowoff,528,name)
   if row==0:state[9]=name
   else:state[15:17]=[BASE+rowoff,name]
   state[18:20]=[name,BASE+rowoff];state[24]=fallback
   if not name:assert row==rows;break
   assert row<rows
   if row:row_edges+=1;snapshot(1)
   state[25]=state[19];state[20:22]=[BASE+QUERY,name]
   keyoff=name-BASE;j=0
   while True:
    state[26:28]=[state[21],state[20]];left=initial[QUERY+j];right=image[keyoff+j];event(QUERY+j,2,left);event(keyoff+j,2,right);query_events.extend((QUERY+j,2,left));state[10:12]=[left,right]
    assert j<maximum
    if left!=right:
     state[12]=0xffffffff if left<right else 1;state[22]=state[12];state[23]=state[25];break
    state[13:15]=[BASE+keyoff+j+1,BASE+QUERY+j+1];state[20:22]=[state[14],state[13]];state[22]=0
    if left==0:
     selected=row;result=struct.unpack_from('<I',image,rowoff+8)[0];event(rowoff+8,8,result);break
    string_edges+=1;snapshot(2);j+=1
   if selected>=0:break
  oid,observed_result,count=struct.unpack('<3Q',source.read(24));trace=list(struct.unpack('<'+str(count*3)+'Q',source.read(count*24)))
  assert (oid,observed_result)==(ident,result) and trace==events
  assert all(n[k]=='0' for k in ('input_errors','access_errors','errors')) and all(int(n[k])==result for k in ('result','traced','expected'))
  assert int(n['selected'])==selected and int(n['events'])==count and int(n['query_reads'])*3==len(query_events)
  all_traces[ident]=events;query_traces[ident]=query_events
  native_rows.append(dict(id=ident,table=tid,kind=kind,query_bytes=len(query),fallback=fallback,selected=selected,result=result,source_reads=count,query_reads=len(query_events)//3,row_backedges=row_edges,string_backedges=string_edges,maximum_query_offset=max(query_events[::3])-QUERY,errors=0))
 assert not source.read(1)
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  ident=int(c['id']);variant=int(c['variant']);n=native_rows[ident];expected=all_traces[ident] if variant==1 else query_traces[ident]
  assert int(c['result'])==n['result'] and int(c['events'])*3==len(expected) and int(c['calls'])==int(c['pending'])+3
  edges=[n['row_backedges'],n['string_backedges']] if variant==1 else [0,0]
  assert [int(c['phase1']),int(c['phase2'])]==edges and int(c['pending'])==sum(edges)
 seen=set();event_count={1:0,2:0,3:0,4:0}
 with packed_stream(raw/'compiled/histories.bin.z.gz') as stream:
  while h:=stream.read(24):
   variant,ident,count=struct.unpack('<3Q',h);assert (variant,ident) not in seen and variant in (1,2,3,4);expected=all_traces[ident] if variant==1 else query_traces[ident];assert len(expected)==count*3
   assert stream.read(count*24)==struct.pack('<'+str(count*3)+'Q',*expected) and stream.read(8192)==inputs[ident];seen.add((variant,ident));event_count[variant]+=count
 assert seen=={(v,i) for v in (1,2,3,4) for i in range(len(native))}
 snapshots=set()
 with packed_stream(raw/'compiled/pending.bin.z.gz') as stream:
  while h:=stream.read(24):
   variant,ident,count=struct.unpack('<3Q',h);assert variant==1 and (ident,count) not in snapshots
   frame=struct.unpack('<128Q',stream.read(1024));assert frame==pending[ident,count],(ident,count,[(i,a,b) for i,(a,b) in enumerate(zip(frame,pending[ident,count])) if a!=b])
   assert stream.read(8192)==inputs[ident];snapshots.add((ident,count))
 assert snapshots==set(pending)
 assert table('compiled/verdict.csv')==[dict(cases='8736',admitted='10',errors='0')]
 measures=[];code=[];state_rows=[];boundaries=[];outlining=[];function_code=[]
 for a in table('compiled/admission.csv'):
  variant=int(a['variant']);tid=int(a['table']);label=str(variant)+('' if tid<0 else '-'+str(tid));log=read('compiled/'+label+'-verifier.log');work,limit,maximum,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  obj=gzip.decompress((raw/(label+'.o.gz')).read_bytes());assert btf_linkage(obj)['constant_lookup_step']==1
  if variant:
   assert a['rc']=='0' and all("('"+name+"') is safe for any args" in log for name in ('constant_lookup_step','probe_read'));rejection=''
  else:assert int(a['rc'])<0;rejection=next(l.strip() for l in log.splitlines() if 'too complex' in l or 'infinite loop detected' in l)
  lines=read('shape-'+label+'.log').splitlines();i=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[i+1].split(','));assert (slots,loops,remaining,cuts)=={0:(6,2,2,0),1:(29,2,0,2),2:(6,0,0,0),3:(6,0,0,0),4:(6,0,0,0)}[variant]
  selected=[c for c in cases if int(c['variant'])==variant and (tid<0 or int(c['table'])==tid)]
  measures.append(dict(variant=variant,table=tid,load_rc=a['rc'],processed=work,limit=limit,total_states=total,peak_states=peak,instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_words=slots,record_bytes=size,spills=spills,remaining_loops=remaining,cuts=cuts,cases=len(selected),events=sum(int(c['events']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
  if variant==2:
   peel=[l.split(',') for l in lines if l.startswith('peel,')];assert int(peel[0][2])==tables[tid][1]+1 and len(peel)==tables[tid][1]+1 and all(int(p[2])==tables[tid][2] for p in peel[1:])
   assert 'joined_literal_loads_folded,1' in lines
  if variant>=3:
   helpers=[l.split(',') for l in lines if l.startswith('outlined_comparison,')];assert len(helpers)==tables[tid][1]
   ir=read(label+'.ll')
   for _,name,glob,offset,bound in helpers:
    assert "('"+name+"') is safe for any args" in log and btf_linkage(obj)[name]==1 and symbol_visibility(obj,name)==0
    start=re.search(r'^define [^\n]*@'+name+r'\(',ir,re.M).start();body=ir[start:ir.index('\n}',start)]
    assert 'noinline' in ir and 'load ' not in body and '@probe_read(' in body
    outlining.append(dict(variant=variant,table=tid,helper=name,literal_global=glob,literal_byte_offset=offset,source_NUL_bound=bound,physical_arguments='i64 query_address',physical_return='i32 equality predicate' if variant==4 else 'i32 strcmp result',source_loops=0,saved_loop_values=0,named_independent_check=1,raw=str(raw)))
  if args.before and variant<3:
   before=gzip.decompress((args.before/(label+'.o.gz')).read_bytes());old,new=sections(before),sections(obj)
   for section in ('.text','syscall'):
    assert old[section]==new[section]
    code.append(dict(variant=variant,table=tid,section=section,bytes=len(new[section]),instructions_identical=1,before=str(args.before),after=str(raw)))
  symbol_sections=sections(obj);strings=symbol_sections['.strtab']
  for no,info,other,section,value,symbol_bytes in struct.iter_unpack('<IBBHQQ',symbol_sections['.symtab']):
   name=strings[no:strings.index(0,no)].decode()
   if info&15!=2 or not symbol_bytes:continue
   checked="('"+name+"') is safe for any args" in log
   function_code.append(dict(variant=variant,table=tid,function=name,BPF_slots=symbol_bytes//8,named_independent_check=int(checked),ELF_visibility=other&3,raw=str(raw)))
  if variant!=1:continue
  ir=read('1.ll');start=re.search(r'^define [^\n]*@constant_lookup_step\(',ir,re.M).start();body=ir[start:ir.index('\n}',start)];fields={name:int(i) for name,i in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions=dict(re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M));pre=read('shape-1.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];original=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
  def origin(v):
   if not v.startswith('%'):return v
   e=definitions[v];cast=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',e)
   if cast:return origin(cast[1])
   reload=re.match(r'load i64, ptr (%state\.slot\w*)',e)
   return 'reload word '+str(fields[reload[1]]) if reload else v
  stores={i:set() for i in range(slots)}
  for v,f in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[f]].add(origin(v))
  state_rows.extend(dict(word=i,byte_offset=i*8,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+original.get(v,'') for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(slots))
  for m in re.finditer(r'^(pending\w*):([^\n]*)\n((?:  [^\n]*\n)*)',body,re.M):
   phase=re.search(r'store i64 (\d+), ptr '+re.escape(next(f for f,i in fields.items() if i==4)),m[3])[1];predecessor=re.search(r'%([\w.]+)',m[2])[1];block=body.split(predecessor+':',1)[1].split('\n\n',1)[0];assignments=[str(fields[f])+' <- '+origin(v) for v,f in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',block)]
   boundaries.append(dict(phase=phase,cut_predecessor=predecessor,resume_header=dict(re.findall(r'^phase,(\d+),(.+)$','\n'.join(lines),re.M))[phase],assignments=';'.join(assignments),pending=sum(int(c['phase'+phase]) for c in selected),raw=str(raw)))
 write('function-code.csv',function_code);write('outlining.csv',outlining);write('measurements.csv',measures);write('saved-state.csv',state_rows);write('boundaries.csv',boundaries);write('native.csv',native);write('native-edges.csv',native_rows);write('cases.csv',cases)
 if code:write('code-comparison.csv',code)
 entries=[]
 for tid,(off,rows,maximum) in enumerate(tables):
  for row in range(rows+1):
   pointer=u64(off+16*row);name=cstring(pointer-BASE) if pointer else b'';entries.append(dict(table=tid,row=row,key_hex=name.hex(),bytes_including_NUL=len(name)+1 if pointer else 0,value_bits=struct.unpack_from('<I',image,off+16*row+8)[0],literal_offset=pointer-BASE if pointer else '',sentinel=int(not pointer),raw=str(raw)))
 write('table-entries.csv',entries)
 write('tables.csv',[dict(table=i,name=NAMES[i],source_rows=r,source_name_reads_bound=r+1,maximum_literal_bytes=m,table_peel_count=r+1,comparison_peel_count=m,record_words=6,saved_loop_values=0,raw=str(raw)) for i,(off,r,m) in enumerate(tables)])
 write('coverage.csv',[dict(category=label,original_cases=len(rs),compiled_comparisons=4*len(rs),query_reads=sum(r['query_reads'] for r in rs),source_reads=sum(r['source_reads'] for r in rs),row_backedges=sum(r['row_backedges'] for r in rs),string_backedges=sum(r['string_backedges'] for r in rs),errors=0) for label,pred in [('found',lambda r:r['selected']>=0),('absent',lambda r:r['selected']<0),('negative_result_bits',lambda r:r['result']>=0x80000000),('NUL_suffix',lambda r:r['kind']==4),('long_query',lambda r:r['query_bytes']>=1023),('changed_byte_or_NUL',lambda r:r['kind']==2)] if (rs:=[r for r in native_rows if pred(r)])])
 selection=json.loads(read('selection.json'));assert selection['row']['function']=='lookup_constant';write('priority.csv',[dict(function='lookup_constant',wk_run=selection['wk_run'],busybox_paths=selection['row']['paths_blocked'],cause=selection['row']['cause'],scope='three source table specializations with independently verified comparisons;generic original remains open',original_admission_gain=0,new_operations=0)])
 write('attempts.csv',[dict(raw='results/proto-constant-table-outline-20261014-preflight/',outcome='Focused C++ preparation and code emission;no guest requested'),dict(raw='results/proto-constant-table-outline-20261014-01/',outcome='Separate native/compiled KVM;2184 originals/6552 comparisons;seven admitted forms;plain outlining costs more'),dict(raw=str(raw),outcome='Add equality-result projection;separate native/compiled KVM;2184 originals/8736 comparisons;ten admitted forms')])
 if args.plain_raw:
  prior=args.plain_raw
  def prior_read(name):return gzip.decompress((prior/(name+'.gz')).read_bytes())
  assert prior_read('native/cases.csv')==read('native/cases.csv').encode()
  assert prior_read('native/oracle.bin')==gzip.decompress((raw/'native/oracle.bin.gz').read_bytes())
  assert prior_read('source.bc')==gzip.decompress((raw/'source.bc.gz').read_bytes())
  old_cases=list(csv.DictReader(io.StringIO(prior_read('compiled/cases.csv').decode())))
  assert old_cases==[c for c in cases if int(c['variant'])<4] and len(old_cases)==6552
  assert list(csv.DictReader(io.StringIO(prior_read('compiled/verdict.csv').decode())))==[dict(cases='6552',admitted='7',errors='0')]
  for name in ('histories.bin.z','pending.bin.z'):
   old=gzip.decompress(prior_read('compiled/'+name));new=gzip.decompress(gzip.decompress((raw/('compiled/'+name+'.gz')).read_bytes()));assert new.startswith(old)
   if name.startswith('pending'):assert new==old
  for variant,tid in [(0,-1),(1,-1)]+[(v,t) for v in (2,3) for t in range(3)]:
   label=str(variant)+('' if tid<0 else '-'+str(tid));old=sections(prior_read(label+'.o'));new=sections(gzip.decompress((raw/(label+'.o.gz')).read_bytes()))
   for section in ('.text','syscall'):
    assert old[section]==new[section];code.append(dict(variant=variant,table=tid,section=section,bytes=len(new[section]),instructions_identical=1,before=str(prior),after=str(raw)))
  write('code-comparison.csv',code)
  write('replay.csv',[dict(before=str(prior),after=str(raw),original_cases=2184,unchanged_compiled_cases=6552,source_IR_identical=1,all_original_reads_identical=1,all_prior_compiled_reads_and_final_images_identical=1,all_pending_frames_identical=1,BPF_code_sections_identical=16,errors=0)])
 deltas=[]
 for tid in range(3):
  for before,after in ((2,3),(3,4),(2,4)):
   b=next(r for r in measures if r['variant']==before and r['table']==tid);a=next(r for r in measures if r['variant']==after and r['table']==tid)
   deltas.append(dict(table=tid,before_variant=before,after_variant=after,processed_delta=a['processed']-b['processed'],BPF_slots_delta=int(a['instructions'])-int(b['instructions']),JIT_bytes_delta=int(a['jit_bytes'])-int(b['jit_bytes']),record_bytes_delta=a['record_bytes']-b['record_bytes'],raw=str(raw)))
 write('deltas.csv',deltas)
 print(json.dumps(dict(original_cases=len(native),compiled_comparisons=len(cases),events=event_count,pending_frames=len(snapshots),all_128_words_checked=len(snapshots),errors=0,measurements=measures),indent=2))
if __name__=='__main__':main()
