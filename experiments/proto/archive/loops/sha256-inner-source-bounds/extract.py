#!/usr/bin/env python3
"""Audit SHA results, memory-event replay, schedule persistence and stock checks."""
import argparse,csv,gzip,io,json,re,hashlib,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
MASK=0xffffffff
IV=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]
def rotate(v,n):return ((v>>n)|(v<<(32-n)))&MASK
def compress(data,state,K):
 W=list(struct.unpack('>16I',data))
 for i in range(16,64):W.append((W[i-16]+(rotate(W[i-15],7)^rotate(W[i-15],18)^(W[i-15]>>3))+W[i-7]+(rotate(W[i-2],17)^rotate(W[i-2],19)^(W[i-2]>>10)))&MASK)
 a,b,c,d,e,f,g,h=state;groups={}
 for i in range(64):
  t=(h+(rotate(e,6)^rotate(e,11)^rotate(e,25))+((e&f)^((~e)&g))+K[i]+W[i])&MASK
  u=((rotate(a,2)^rotate(a,13)^rotate(a,22))+((a&b)^(a&c)^(b&c)))&MASK
  a,b,c,d,e,f,g,h=(t+u)&MASK,a,b,c,(d+t)&MASK,e,f,g
  if (i+1)%8==0:groups[i+1]=[a,b,c,d,e,f,g,h]
 return W,[(v+w)&MASK for v,w in zip(state,[a,b,c,d,e,f,g,h],strict=True)],groups
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--negative-raw',type=Path);args=p.parse_args();raw=args.raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def table(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(n,rows):
  with (HERE/n).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/n).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ['native','native-expanded','compiled'])
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==40 and len(cases)==80
 declaration=next(l for l in read('source.ll').splitlines() if l.startswith('@sha256_K ='))
 K=[int(v)&MASK for v in re.findall(r'i32 (-?\d+)',declaration)];assert len(K)==64
 rows=[];phases=[0]*4;total_reads=total_writes=total_events=0;expected_pending={};case_models={};native_histories={}
 for n,line in zip(native,read('native/oracle.txt').splitlines(),strict=True):
  assert all(n[k]=='0' for k in ['model_errors','trace_errors','access_errors','errors','result'])
  ident,blocks,shift,pattern,alias=[int(n[k]) for k in ['id','blocks','shift','pattern','alias']];start=1024+shift;stateoff=start if alias else 128;length=blocks*64-9
  image=bytearray(b'\xa5'*8192);message=bytes(((i*37+(i>>3)+blocks*11)&255) if pattern else 0 for i in range(length));padded=message+b'\x80'+(length*8).to_bytes(8,'big');image[start:start+len(padded)]=padded;image[stateoff:stateoff+32]=struct.pack('<8I',*IV);image[4096:4352]=struct.pack('<64I',*K)
  message=bytes(image[start:start+length]);padded=bytes(image[start:start+blocks*64]);assert hashlib.sha256(message).hexdigest()==n['digest']
  plans=[];state=IV.copy()
  for b in range(blocks):initial_state=state.copy();W,state,groups=compress(padded[b*64:b*64+64],state,K);plans.append((W,state,groups,initial_state))
  assert ''.join(f'{v:08x}' for v in state)==n['digest']
  data=list(map(int,line.split()));oid,result,count=data[:3];assert oid==ident and result==0 and len(data)==3+3*count and count==int(n['events'])
  events=[data[i:i+3] for i in range(3,len(data),3)];reads=writes=zero=written=statewritten=0;block=0;seen=[0]*4;lastK=-1
  case_models[ident]=(start,stateoff,blocks,plans)
  for event_index,(off,flags,value) in enumerate(events,1):
   if flags==0:
    assert value==0 and off in range(1,5);seen[off-1]+=1
    expected_pending[ident,event_index]=(off,block,lastK+1,bytes(image))
    if off==1:assert written==64 and statewritten==8;block+=1;written=statewritten=0;lastK=-1
    elif off==2:assert written==8 and statewritten==0
    elif off==3:assert written in [24,32,40,48,56] and statewritten==0
    else:assert written==64 and statewritten==0 and lastK in [7,15,23,31,39,47,55]
    continue
   assert not flags&512;width=(flags&255)>>1;assert off+width<=8192
   if flags&256:
    writes+=1
    if width==64:
     assert off in [6144,6208,6272,6336] and value==0 and zero<8
     if zero<4:assert block==0 and written==statewritten==0
     else:assert block==blocks-1 and written==64 and statewritten==8
     zero+=1;image[off:off+64]=b'\0'*64
    else:
     assert width==4
     if 6144<=off<6400:
      assert off==6144+written*4 and value==plans[block][0][written];written+=1
     else:
      assert written==64 and off==stateoff+statewritten*4 and value==plans[block][1][statewritten];statewritten+=1
     image[off:off+4]=value.to_bytes(4,'little')
   else:
    reads+=1;assert width==4 and int.from_bytes(image[off:off+4],'little')==value
    if 4096<=off<4352:lastK=(off-4096)//4
  assert block==blocks-1 and written==64 and statewritten==8 and zero==8 and seen==[blocks-1,blocks,5*blocks,7*blocks]
  assert image[6144:6400]==bytes(256) and image[stateoff:stateoff+32]==struct.pack('<8I',*state)
  assert sum(seen)==int(n['backedges'])==14*blocks-1
  native_histories[ident]=(data[3:],bytes(image))
  phases=[a+b for a,b in zip(phases,seen,strict=True)];total_reads+=reads;total_writes+=writes;total_events+=count
  rows.append(dict(id=ident,blocks=blocks,input_shift=shift,input_aliases_state=alias,pattern=pattern,message_bytes=length,digest=n['digest'],hashlib_match=1,source_reads=reads,source_writes=writes,schedule_word_writes=64*blocks,chain_word_writes=8*blocks,zeroed_bytes=512,backedges=sum(seen),events=count,errors=0))
 error_cols=['trace_errors','prefix_errors','final_errors','model_errors','result_errors','access_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors']
 for c in cases:
  assert all(c[k]=='0' for k in error_cols)
  r=rows[int(c['id'])];q=int(c['quantum']);B=r['blocks']
  expected={1:[B-1,B,5*B,7*B],2:[B-1,0,0,0],3:[B-1,7*B,0,0]}[q]
  assert int(c['events'])==r['events'] and int(c['pending'])==sum(expected)
  assert [int(c[f'phase{i}']) for i in range(1,5)]==expected and all(c[f'phase{i}']=='0' for i in range(5,65))
 assert table('compiled/verdict.csv')==[dict(cases='80',admitted='2',errors='0')]
 assert read('native-expanded/oracle.txt')==read('native/oracle.txt')
 assert len(table('native-expanded/cases.csv'))==40 and all(r['errors']=='0' for r in table('native-expanded/cases.csv'))
 histories=set()
 with gzip.GzipFile(fileobj=io.BytesIO(gzip.decompress((raw/'compiled/histories.bin.z.gz').read_bytes()))) as stream:
  while header:=stream.read(24):
   assert len(header)==24;q,ident,count=struct.unpack('<3Q',header);assert q in (1,3) and (q,ident) not in histories
   events,image=native_histories[ident];assert len(events)==count*3
   assert stream.read(count*24)==struct.pack('<'+str(count*3)+'Q',*events)
   assert stream.read(8192)==image;histories.add((q,ident))
 assert histories=={(q,ident) for q in (1,3) for ident in range(40)}
 # The saved words are checked with SHA arithmetic and source phase positions,
 # not by evaluating LLVM or BPF. The baseline checks its common contract;
 # both new forms check all 128 captured words, including unused cells.
 snapshot_counts={q:0 for q in (1,2,3)};exact_counts={q:0 for q in (1,2,3)}
 with gzip.GzipFile(fileobj=io.BytesIO(gzip.decompress((raw/'compiled/pending.bin.z.gz').read_bytes()))) as stream:
  while header:=stream.read(24):
   assert len(header)==24;q,ident,count=struct.unpack('<3Q',header)
   frame=struct.unpack('<128Q',stream.read(1024));image=stream.read(8192)
   edge,block,rounds,expected_image=expected_pending[ident,count];assert image==expected_image
   start,stateoff,B,plans=case_models[ident];state_address=(1<<32)+stateoff;data_address=(1<<32)+start
   phase={1:edge,2:1,3:1 if edge==1 else 2}[q]
   assert list(frame[:6])==[state_address,data_address,B,0,phase,0xa55a1234deadcafe]
   snapshot_counts[q]+=1
   if q==1:continue
   W,sums,groups,initial_state=plans[block]
   model=[0]*128;model[:9]=[state_address,data_address,B,0,phase,0xa55a1234deadcafe,state_address,data_address,B]
   model[9:16]=[state_address+4*j for j in range(1,8)];model[16:24]=IV
   cursor=data_address+64*block;remaining=B-block
   if q==2:
    assert edge==1
    model[24:32]=sums;model[32:34]=[remaining-1,cursor+64]
    model[34:42]=list(reversed(sums));model[42:45]=[cursor+64,remaining-1,cursor]
   else:
    assert edge in (1,4)
    completed=64 if edge==1 else rounds;after=groups[completed]
    # Physical source spill order is h,d,g,c,f,b,e,a.
    model[24:32]=[after[i] for i in (7,3,6,2,5,1,4,0)]
    model[32]=56 if edge==1 else completed
    model[33:41]=sums if edge==1 else (initial_state if block else [0]*8)
    model[41:43]=[remaining-1,cursor+64] if edge==1 else ([remaining,cursor] if block else [0,0])
    model[43:51]=list(reversed(sums if edge==1 else initial_state))
    model[51:54]=[cursor+64,remaining-1,56] if edge==1 else [cursor,remaining,completed]
    model[54:62]=groups[56] if edge==1 else after
    model[62:64]=[remaining,cursor];model[64:72]=initial_state
    model[72]=56 if edge==1 else completed-8
   assert list(frame)==model,(q,ident,count,[(i,a,b) for i,(a,b) in enumerate(zip(frame,model)) if a!=b])
   exact_counts[q]+=1
 measures=[];saved=[];boundaries=[];bounds=[]
 for a in table('compiled/admission.csv'):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log') if q!=2 else ''
  if q!=2:
   work,limit,ms,ts,ps=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  else:work=limit=ms=ts=ps='';assert a['rc']=='-2' and 'BPF stack limit is exceeded' in read('codegen-2.log')
  if q in (1,3):
   assert a['rc']=='0' and all(f"('{f}') is safe for any args" in log for f in ['sha256_blocks_step','probe_read','probe_zero','zero_words'])
   reject=''
  elif q==0:
   assert int(a['rc'])<0;reject=next(l.strip() for l in log.splitlines() if 'too complex' in l or 'too large' in l or 'infinite loop detected' in l)
  else:reject='BPF backend stack exceeds unchanged 512-byte limit; no object or verifier load'
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','))
  assert (slots,loops,cuts)=={0:(6,4,0),1:(92,4,4),2:(45,1,1),3:(73,2,2)}[q]
  if q>=2:
   trip_rows=[line.split(',')[1:] for line in lines if line.startswith('source_bound,')]
   assert [int(r[1]) for r in trip_rows]==([2,6,8] if q==2 else [2,6])
   bounds.extend(dict(variant=q,header=h,exact_source_trips=n,transformation='full unroll before generic back-edge cut') for h,n in trip_rows)
  selected=[c for c in cases if int(c['quantum'])==q]
  measures.append(dict(variant=q,load_rc=a['rc'] if q!=2 else '',build_result='stack_limit' if q==2 else 'emitted',instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],scalar_record_bytes=size,fixture_schedule_bytes=256,total_retained_bytes=size+256,spills=spills,cuts=cuts,processed=work,limit=limit,max_states_per_insn=ms,total_states=ts,peak_states=ps,cases=len(selected),source_reads=total_reads if selected else 0,source_writes=total_writes if selected else 0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),snapshots=snapshot_counts.get(q,0),full_128_word_checks=exact_counts.get(q,0),errors=0,rejection=reject,raw=str(raw)))
  if not q:continue
  ir=read(f'{q}.ll');start=ir.index('define i64 @sha256_blocks_step(');body=ir[start:ir.index('\n}',start)]
  fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
  pre=read(f'shape-{q}.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
  def origin(v):
   if not v.startswith('%'):return v
   expr=definitions[v];conv=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
   if conv:return origin(conv[1])
   reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
   return 'reload word '+str(fields[reload[1]]) if reload else v
  stores={i:set() for i in range(slots)}
  for value,field in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
  saved.extend(dict(variant=q,word=i,byte_offset=i*8,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+source_defs.get(v,definitions.get(v,'')) for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(slots))
  for line in lines:
   if not line.startswith('phase,'):continue
   _,phase,header=line.split(',');phase=int(phase)
   # Locate the real cut predecessor rather than infer marker/phase equality.
   candidates=list(re.finditer(r'^(pending\w*):([^\n]*)\n((?:  [^\n]*\n)*)',body,re.M))
   match=next(m for m in candidates if re.search(r'store i64 '+str(phase)+r', ptr '+re.escape(next(f for f,i in fields.items() if i==4)),m[3]))
   predecessor=re.search(r'%([\w.]+)',match[2])[1]
   cutbody=body.split(predecessor+':',1)[1].split('\n\n',1)[0]
   assignments=[str(fields[f])+' <- '+origin(v) for v,f in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',cutbody)]
   boundaries.append(dict(variant=q,phase=phase,cut_predecessor=predecessor,resume_header=header,cut_assignments=';'.join(assignments),pending_block=match[1],raw=str(raw)))
 selection=json.loads(read('selection.json'));b=selection['blocker'];assert b['callee']=='sha256_blocks_generic' and b['functions']==841 and b['cause'].startswith('verifier_limit:')
 write('saved-state.csv',saved);write('boundaries.csv',boundaries);write('source-bounds.csv',bounds)
 write('priority.csv',[dict(function=b['callee'],wk_run=selection['wk_run'],busybox_paths=b['functions'],cause=b['cause'],original_admission_gain=0,new_operations=0)])
 write('native.csv',rows);write('cases.csv',[{k:c[k] for k in ['quantum','id','events','calls','pending','phase1','phase2','phase3','phase4']}|dict(errors=0) for c in cases]);write('measurements.csv',measures)
 write('coverage.csv',[dict(category=label,original_calls=len(s),compiled_comparisons=2*len(s),blocks=sum(r['blocks'] for r in s),errors=0) for label,pred in [('one_block',lambda r:r['blocks']==1),('multiple_blocks',lambda r:r['blocks']>1),('unaligned_input',lambda r:r['input_shift']!=0),('input_aliases_state',lambda r:r['input_aliases_state']),('long_step_sequence',lambda r:r['blocks']==17)] if (s:=[r for r in rows if pred(r)])])
 # The first failed compiler construction also fails as native LLVM output.
 # Its observed first chain store equals the first eight rounds' sum, while
 # all source reads and schedule writes up to that point still agree.
 if args.negative_raw:
  prior=args.negative_raw
  bad_native=[list(map(int,line.split())) for line in gzip.decompress((prior/'native-expanded/oracle.txt.gz').read_bytes()).decode().splitlines()]
  bad_bpf={};diagnostics=[]
  with gzip.GzipFile(fileobj=io.BytesIO(gzip.decompress((prior/'compiled/histories.bin.z.gz').read_bytes()))) as stream:
   while header:=stream.read(24):
    q,ident,count=struct.unpack('<3Q',header);events=list(struct.unpack('<'+str(count*3)+'Q',stream.read(count*24)));stream.read(8192)
    if q==2:bad_bpf[ident]=events
  for ident,data in enumerate(bad_native):
   original,_=native_histories[ident];bad=data[3:];assert bad_bpf[ident]==bad and len(original)==len(bad)
   first=next(i for i in range(0,len(bad),3) if original[i:i+3]!=bad[i:i+3]);assert first//3==329
   start,stateoff,B,plans=case_models[ident];assert bad[first:first+2]==[stateoff,264]
   assert bad[first+2]==(IV[0]+plans[0][2][8][0])&MASK
   diagnostics.append(dict(id=ident,first_different_event=first//3,byte_offset=stateoff,source_after_64_rounds=original[first+2],bad_after_8_rounds=bad[first+2],bad_native_and_bpf_histories_equal=1,raw=str(prior)))
  write('negative-controls.csv',diagnostics)
 write('attempts.csv',[dict(stage='initial KVM pair',raw='results/proto-sha256-inner-bounds-20261014-01/',outcome='40 native cases and all BPF forms run; baseline/partial expansion pass; full expansion has 560 trace/image error counts on 40 cases; 64-MiB uncut log returns ENOSPC with terminal million-instruction rejection'),dict(stage='native expansion and exact BPF replay',raw='results/proto-sha256-inner-bounds-20261014-02/',outcome='40 native expanded clones reproduce incorrect feed-forward values after first eight rounds; exact old BPF replay preserves same 560 errors; first history difference at chain store'),dict(stage='LCSSA repair build',raw='results/proto-sha256-inner-bounds-20261014-03/',outcome='Selected exit values repaired before full expansion; BPF emission exceeds unchanged 512-byte stack limit; no KVM'),dict(stage='final native and compiled KVM',raw=str(raw),outcome='40 original cases plus 40 expanded-native controls pass; baseline and partial expansion give 80 compiled matches; full expansion remains codegen stack failure')])
 print(json.dumps(dict(original_calls=40,compiled_comparisons=80,expanded_native_cases=40,events=2*total_events,source_reads=2*total_reads,source_writes=2*total_writes,pending=snapshot_counts,full_record_checks=exact_counts,errors=0,measurements=measures),indent=2))
if __name__=='__main__':main()
