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
 a,b,c,d,e,f,g,h=state
 for i in range(64):
  t=(h+(rotate(e,6)^rotate(e,11)^rotate(e,25))+((e&f)^((~e)&g))+K[i]+W[i])&MASK
  u=((rotate(a,2)^rotate(a,13)^rotate(a,22))+((a&b)^(a&c)^(b&c)))&MASK
  a,b,c,d,e,f,g,h=(t+u)&MASK,a,b,c,(d+t)&MASK,e,f,g
 return W,[(v+w)&MASK for v,w in zip(state,[a,b,c,d,e,f,g,h],strict=True)]
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def table(n):return list(csv.DictReader(io.StringIO(read(n))))
 def write(n,rows):
  with (HERE/n).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/n).stat().st_size<=1000000
 assert all(read(m+'/control.rc').strip()=='0' for m in ['native','compiled'])
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==40 and len(cases)==80
 declaration=next(l for l in read('source.ll').splitlines() if l.startswith('@sha256_K ='))
 K=[int(v)&MASK for v in re.findall(r'i32 (-?\d+)',declaration)];assert len(K)==64
 rows=[];phases=[0]*4;total_reads=total_writes=total_events=0
 for n,line in zip(native,read('native/oracle.txt').splitlines(),strict=True):
  assert all(n[k]=='0' for k in ['model_errors','trace_errors','access_errors','errors','result'])
  ident,blocks,shift,pattern,alias=[int(n[k]) for k in ['id','blocks','shift','pattern','alias']];start=1024+shift;stateoff=start if alias else 128;length=blocks*64-9
  image=bytearray(b'\xa5'*8192);message=bytes(((i*37+(i>>3)+blocks*11)&255) if pattern else 0 for i in range(length));padded=message+b'\x80'+(length*8).to_bytes(8,'big');image[start:start+len(padded)]=padded;image[stateoff:stateoff+32]=struct.pack('<8I',*IV);image[4096:4352]=struct.pack('<64I',*K)
  message=bytes(image[start:start+length]);padded=bytes(image[start:start+blocks*64]);assert hashlib.sha256(message).hexdigest()==n['digest']
  plans=[];state=IV.copy()
  for b in range(blocks):W,state=compress(padded[b*64:b*64+64],state,K);plans.append((W,state))
  assert ''.join(f'{v:08x}' for v in state)==n['digest']
  data=list(map(int,line.split()));oid,result,count=data[:3];assert oid==ident and result==0 and len(data)==3+3*count and count==int(n['events'])
  events=[data[i:i+3] for i in range(3,len(data),3)];reads=writes=zero=written=statewritten=0;block=0;seen=[0]*4;lastK=-1
  for off,flags,value in events:
   if flags==0:
    assert value==0 and off in range(1,5);seen[off-1]+=1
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
  phases=[a+b for a,b in zip(phases,seen,strict=True)];total_reads+=reads;total_writes+=writes;total_events+=count
  rows.append(dict(id=ident,blocks=blocks,input_shift=shift,input_aliases_state=alias,pattern=pattern,message_bytes=length,digest=n['digest'],hashlib_match=1,source_reads=reads,source_writes=writes,schedule_word_writes=64*blocks,chain_word_writes=8*blocks,zeroed_bytes=512,backedges=sum(seen),events=count,errors=0))
 error_cols=['trace_errors','prefix_errors','final_errors','model_errors','result_errors','access_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors']
 for c in cases:
  assert all(c[k]=='0' for k in error_cols) and all(c[f'phase{i}']=='0' for i in range(5,65));r=rows[int(c['id'])];q=int(c['quantum']);assert int(c['events'])==r['events'] and int(c['pending'])==r['backedges']//q
  if q==1:assert [int(c[f'phase{i}']) for i in range(1,5)]==[r['blocks']-1,r['blocks'],5*r['blocks'],7*r['blocks']]
 assert table('compiled/verdict.csv')==[dict(cases='80',admitted='2',errors='0')]
 measures=[]
 for a in table('compiled/admission.csv'):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,ms,ts,ps=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert a['rc']=='0' and all(f"('{f}') is safe for any args" in log for f in ['sha256_blocks_step','probe_read','probe_zero','zero_words'])
   if q==16:assert "('parser_group_16') is safe for any args" in log
   reject=''
  else:assert int(a['rc'])<0;reject=next(l.strip() for l in log.splitlines() if 'too complex' in l or 'too large' in l or 'infinite loop detected' in l)
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==4 and (remaining,cuts)==((0,4) if q else (4,0))
  if q:assert (slots,size,spills)==(92,736,86)
  assert 'scratch_total,256' in lines and 'actual_inlined_calls,0' in lines;selected=[c for c in cases if int(c['quantum'])==q]
  measures.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],scalar_record_bytes=size,persistent_schedule_bytes=256,total_saved_bytes=size+256,spills=spills,cuts=cuts,remaining_loops=remaining,processed=work,limit=limit,max_states_per_insn=ms,total_states=ts,peak_states=ps,cases=len(selected),source_reads=total_reads if q else 0,source_writes=total_writes if q else 0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=reject,raw=str(raw)))
 selection=json.loads(read('selection.json'));b=selection['blocker'];assert b['callee']=='sha256_blocks_generic' and b['functions']==841 and not selection['previous_measured_readmes'] and b['cause'].startswith('verifier_limit:')
 ir=read('1.ll');start=ir.index('define i64 @sha256_blocks_step(');body=ir[start:ir.index('\n}',start)];fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 pre=read('shape-1.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
 def origin(v):
  if not v.startswith('%'):return v
  expr=definitions[v];conv=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conv:return origin(conv[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  return 'reload word '+str(fields[reload[1]]) if reload else v
 stores={i:set() for i in range(92)}
 for value,field in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 assert stores[4]=={'1','2','3','4','5'}
 write('saved-state.csv',[dict(word=i,byte_offset=i*8,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+source_defs.get(v,definitions.get(v,'')) for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(92)])
 write('source-values.csv',[dict(value=v,expression=e,raw=str(raw)) for v,e in source_defs.items()])
 original=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];native_edges=[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')];assert original==native_edges
 boundaries=[]
 for phase,latch,header in original:
  blockbody=body.split(header+':',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',blockbody)];cutbody=body.split('source.edge.'+phase+':',1)[1].split('\n\n',1)[0];assignments=[str(fields[f])+' <- '+origin(v) for v,f in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',cutbody)]
  boundaries.append(dict(phase=phase,latch=latch,header=header,cut_edge='source.edge.'+phase,header_loaded_words=';'.join(map(str,loaded)),cut_assignments=';'.join(assignments),native_edges=phases[int(phase)-1],single_step_pending=phases[int(phase)-1],raw=str(raw)))
 write('boundaries.csv',boundaries);write('priority.csv',[dict(function=b['callee'],wk_run=selection['wk_run'],busybox_paths=b['functions'],cause=b['cause'],original_admission_gain=0,new_operations=0)])
 write('native.csv',rows);write('cases.csv',[{k:c[k] for k in ['quantum','id','events','calls','pending','phase1','phase2','phase3','phase4']}|dict(errors=0) for c in cases]);write('measurements.csv',measures)
 write('coverage.csv',[dict(category=label,original_calls=len(s),compiled_comparisons=2*len(s),blocks=sum(r['blocks'] for r in s),errors=0) for label,pred in [('one_block',lambda r:r['blocks']==1),('multiple_blocks',lambda r:r['blocks']>1),('unaligned_input',lambda r:r['input_shift']!=0),('input_aliases_state',lambda r:r['input_aliases_state']),('long_step_sequence',lambda r:r['blocks']==17),('zero_message_bytes',lambda r:not r['pattern']),('mixed_message_bytes',lambda r:r['pattern'])] if (s:=[r for r in rows if pred(r)])])
 write('attempts.csv',[dict(stage='preflight',raw='results/proto-sha256-blocks-20261014-preflight/',outcome='One actual source body; four loops and 256-byte schedule; no KVM'),dict(stage='first KVM pair',raw='results/proto-sha256-blocks-20261014-01/',outcome='40 original/observed calls pass; step independently safe, private zero adapter rejects recombined unbounded address; zero BPF executions'),dict(stage='second KVM pair',raw=str(raw),outcome='Separate checked word-index zero accessor; 40 original/observed and 80 BPF comparisons match all effects and SHA-256 digests; unchanged stock budgets')])
 print(json.dumps(dict(original_calls=40,compiled_comparisons=80,source_reads=2*total_reads,source_writes=2*total_writes,source_backedges=sum(phases),edges_by_phase=phases,events=2*total_events,errors=0,measurements=measures),indent=2))
if __name__=='__main__':main()
