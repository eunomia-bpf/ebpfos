#!/usr/bin/env python3
"""Audit handler order, prefetched prefix bytes and delayed name-cursor stores."""
import argparse,csv,gzip,io,json,re,struct
from pathlib import Path
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
BASE=0x100000000

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def payload(name):
  path=raw/(name+'.gz');data=gzip.decompress(path.read_bytes()) if path.exists() else gzip.decompress(gzip.decompress((raw/(name+'.gz.gz')).read_bytes()));return data
 def read(name):return payload(name).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,rows):
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');inputs=table('native/inputs.csv');handlers=table('native/handlers.csv');assert len(native)==len(inputs)==302 and len(cases)==604
 bycase=defaultdict(list)
 for row in handlers:bycase[int(row['id'])].append(row)
 rows=[];edges=Counter();pending=Counter();coverage=Counter();reads=writes=0;predicates=[]
 for line,n,source in zip(read('native/oracle.txt').splitlines(),native,inputs,strict=True):
  assert all(n[k]=='0' for k in ('model_errors','trace_errors','access_errors','errors')) and n['result']==n['expected']
  values=list(map(int,line.split()));ident,result,count=values[:3];assert ident==int(n['id'])==int(source['id']) and result==int(n['result']) and count==int(n['events']) and len(values)==3+3*count
  state=int(source['state']);text=bytes.fromhex(source['text_hex']);q=int(source['query_offset']);ordered=bycase[ident];assert len(ordered)==int(source['count']) and [int(h['order']) for h in ordered]==list(range(len(ordered)))
  wanted=(2**64-5 if state==2 else 2**64-95);name=BASE+q;visited=0;partial_skips=0
  if not state:
   for h in ordered:
    visited+=1;key=bytes.fromhex(h['key_hex']);prefix=int(h['prefix'])
    if not text.startswith(key):continue
    suffix=bool(text[len(key):])
    if prefix and not suffix:wanted=2**64-22;break
    if not prefix and suffix:partial_skips+=1;continue
    wanted=BASE+6144+64*int(h['physical']);name+=len(key);break
  assert result==wanted and int(n['final_name'])==name and int(n['visited'])==visited
  memory=bytearray(b'\xa5'*32768)
  def put(off,width,value):memory[off:off+width]=value.to_bytes(width,'little')
  for off,width,value in [(2,2,0 if state in (1,2) else 8),(16,8,BASE+(24576 if state==2 else 28672)),(24,8,BASE+1024),(1176,8,0 if state==3 else BASE+4352),(4096,8,BASE+q)]:put(off,width,value)
  memory[q:q+len(text)+1]=text+b'\0'
  for h in ordered:
   phys=int(h['physical']);keyoff=int(h['key_offset']);key=bytes.fromhex(h['key_hex']);prefix=int(h['prefix']);assert keyoff==12288+phys*256
   put(4352+8*int(h['order']),8,BASE+6144+64*phys);put(6144+64*phys,8,0 if prefix else BASE+keyoff);put(6152+64*phys,8,BASE+keyoff if prefix else 0);memory[keyoff:keyoff+len(key)+1]=key+b'\0'
  put(4352+len(ordered)*8,8,0);expected=[]
  def rd(off,width,pointer=False):value=int.from_bytes(memory[off:off+width],'little');expected.append([off,width*2+int(pointer)*512,value]);return value
  def edge(phase):expected.append([phase,0,0])
  flags=rd(2,2)
  if not flags&8:rd(16,8,True)
  else:
   sb=rd(24,8,True)-BASE;array=rd(sb+152,8,True)
   if array:
    cell=array-BASE;handler=rd(cell,8,True)
    if handler:
     sampled=rd(4096,8,True)-BASE
     while handler:
      off=handler-BASE;prefix_pointer=rd(off+8,8,True);key_pointer=prefix_pointer if prefix_pointer else rd(off,8,True);cursor=sampled;key_cursor=key_pointer-BASE;byte=rd(key_cursor,1);matched=True
      while byte:
       if rd(cursor,1)!=byte:matched=False;break
       cursor+=1;key_cursor+=1;byte=rd(key_cursor,1)
       if byte:edge(2)
      if matched:
       suffix_byte=rd(cursor,1);prefix_null=not prefix_pointer;suffix_empty=not suffix_byte
       predicates.append(dict(id=ident,handler_offset=off,named=int(prefix_null),suffix_empty=int(suffix_empty),partial_named_skip=int(prefix_null and not suffix_empty),invalid_empty_prefix=int(not prefix_null and suffix_empty)))
       if not (prefix_null ^ suffix_empty):expected.append([4096,784,BASE+cursor]);break
       if suffix_empty:break
      cell+=8;handler=rd(cell,8,True)
      if handler:edge(1)
  actual=[values[i:i+3] for i in range(3,len(values),3)];assert expected==actual,(ident,expected[:10],actual[:10])
  case_edges=Counter(off for off,f,_ in actual if not f);r=sum(bool(f) and not f&256 for _,f,_ in actual);w=sum(bool(f&256) for _,f,_ in actual);assert sum(case_edges.values())==int(n['backedges']);assert w==int(result<2**64-4095);edges.update(case_edges);reads+=r;writes+=w
  for label,yes in [('success',result<2**64-4095),('unsupported',result==2**64-95),('bad_inode',result==2**64-5),('empty_prefix_rejected',result==2**64-22),('named_partial_skipped',partial_skips),('long_equal_prefix',int(source['padding'])>0),('reverse_handler_storage',int(source['reversed'])),('null_handler_array',state==3),('empty_handler_array',not ordered and state==0),('output_unchanged_on_error',result>=2**64-4095)]:
   if yes:coverage[label]+=1
  rows.append(dict(id=ident,count=len(ordered),state=state,mode=source['mode'],padding=source['padding'],result=result,final_name=name,visited=visited,named_partial_skips=partial_skips,reads=r,writes=w,outer_edges=case_edges[1],prefix_edges=case_edges[2],events=count,errors=0))
 error_cols=('trace_errors','prefix_errors','final_errors','model_errors','result_errors','access_errors','done_errors','invalid_errors','test_run_errors','pending_result_errors')
 for c in cases:
  assert all(c[k]=='0' for k in error_cols) and all(c[f'phase{i}']=='0' for i in range(3,65))
  if c['quantum']=='1':
   row=rows[int(c['id'])];assert int(c['pending'])==row['outer_edges']+row['prefix_edges'];assert int(c['phase1'])==row['outer_edges'] and int(c['phase2'])==row['prefix_edges'];pending.update({1:int(c['phase1']),2:int(c['phase2'])})
 assert edges==pending and all(edges[i]>0 for i in (1,2));assert table('compiled/verdict.csv')==[dict(cases='604',admitted='2',errors='0')]
 measurements=[]
 for a in table('compiled/admission.csv'):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maxstates,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert a['rc']=='0' and "('xattr_resolve_step') is safe for any args" in log
   if q==2:
    for phase in (0,1,2):assert f"('xattr_phase_{phase}') is safe for any args" in log
   rejection=''
  else:assert a['rc']=='-22';rejection=next(l.strip() for l in log.splitlines() if 'infinite loop detected' in l)
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,size,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==2 and (remaining,cuts)==((0,2) if q else (2,0))
  if q:assert (slots,size,spills)==(34,272,28)
  assert 'actual_inlined_calls,0' in lines;selected=[c for c in cases if int(c['quantum'])==q]
  measurements.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=size,spills=spills,cuts=cuts,remaining_loops=remaining,processed=work,limit=limit,max_states_per_insn=maxstates,total_states=total,peak_states=peak,independently_verified_step=int(q>0),independently_verified_phases=3 if q==2 else 0,cases=len(selected),reads=reads if q else 0,writes=writes if q else 0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));b=selection['row'];assert b['function']=='xattr_resolve_name' and b['cause'].startswith(('loop_bound:','verifier_limit:'))
 ir=read('1.ll');start=ir.index('define i64 @xattr_resolve_step(');body=ir[start:ir.index('\n}',start)];fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 pre=read('shape-1.log').split('PRE_CUT_BEGIN\n')[1].split('PRE_CUT_END')[0];source_defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',pre,re.M))
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  return 'reload word '+str(fields[reload[1]]) if reload else value
 stores={i:set() for i in range(34)}
 for value,field in re.findall(r'store i64 (-?[%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 assert {'-22','-95'}<=stores[29]
 write('saved-state.csv',[dict(word=i,byte_offset=8*i,definitions=';'.join(sorted(stores[i])),source_expressions=';'.join(v+' = '+source_defs.get(v,definitions.get(v,'')) for v in sorted(stores[i]) if v.startswith('%')),raw=str(raw)) for i in range(34)])
 write('source-values.csv',[dict(value=name,expression=expr,raw=str(raw)) for name,expr in source_defs.items()])
 original=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];native_edges=[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')];assert original==native_edges==[['1','xattr_resolve_name.bb.14','xattr_resolve_name.bb.5'],['2','xattr_resolve_name.bb.9','xattr_resolve_name.bb.8']]
 boundaries=[]
 for phase,latch,header in original:
  block=body.split(header+':',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',block)];n=int(phase)
  boundaries.append(dict(phase=n,latch=latch,cut_edge='source.edge.'+phase,header=header,header_loaded_words=';'.join(map(str,loaded)),native_edges=edges[n],single_step_pending=pending[n],phase_function_pending=sum(int(c[f'phase{n}']) for c in cases if c['quantum']=='2'),resumption='preserve sampled query and suspended handler; prefix byte already loaded before inner cut; publish output name only after source validation',raw=str(raw)))
 write('boundaries.csv',boundaries);write('priority.csv',[dict(function=b['function'],wk_run=selection['wk_run'],busybox_paths=209,cause=b['cause'],original_admission_gain=0,new_operations=0)])
 write('native.csv',rows);write('inputs.csv',inputs);write('handlers.csv',handlers);write('predicate-decisions.csv',predicates);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]);write('coverage.csv',[dict(category=k,original_calls=v,compiled_comparisons=v*2,errors=0) for k,v in sorted(coverage.items())]);write('measurements.csv',measurements)
 # Native events are independently reconstructed above. Complete record
 # equality is a comparison of compiler representations, not an independent
 # source model of all intermediate spill values.
 blob=payload('compiled/records.bin');stride=(4+256+4)*8;assert len(blob)%stride==0
 records={1:{},2:{}};record_rows=[];phase_counts=Counter();transitions=Counter()
 for pos in range(0,len(blob),stride):
  values=struct.unpack_from('<264Q',blob,pos);variant,ident,call,status=values[:4];frame=values[4:260];control=values[260:]
  assert variant in records and ident<302 and call>0 and status in (0,1)
  assert frame[0]==BASE and frame[1]==BASE+4096 and frame[2:4]==(0,0) and not any(frame[34:]) and control[0]==control[2]==control[3]==0
  assert frame[4] in ((1,2) if status==0 else (3,)) and (frame[5]==0xa55a1234deadcafe if status==0 else frame[5]==rows[ident]['result'])
  key=(ident,call);assert key not in records[variant];entry_phase=0 if call==1 else records[variant][ident,call-1][5];transitions[variant,entry_phase,frame[4],status]+=1;records[variant][key]=values[3:]
  if status==0:phase_counts[(variant,frame[4])]+=1
 assert records[1]==records[2]
 for variant in (1,2):
  for ident in range(302):
   selected=[(call,value) for (case,call),value in records[variant].items() if case==ident];selected.sort();assert selected and [c for c,_ in selected]==list(range(1,len(selected)+1))
   c=next(c for c in cases if int(c['quantum'])==variant and int(c['id'])==ident)
   assert len(selected)==int(c['pending'])+1 and sum(v[0]==0 for _,v in selected)==int(c['pending']) and selected[-1][1][0]==1
   record_rows.append(dict(variant=variant,id=ident,records=len(selected),pending=c['pending'],record_words=256,active_words=34,equal_control_record=1,unused_tail_zero=1,errors=0))
 write('record-comparisons.csv',record_rows)
 phase_rows=[]
 for line in read('shape-2.log').splitlines():
  if line.startswith('outlined_phase,'):
   _,phase,name,header,blocks=line.split(',');phase_rows.append(dict(phase=phase,function=name,resume_header=header,blocks=blocks,record_bytes=272,source_loops=0,pending_with_saved_phase=phase_counts.get((2,int(phase)),0),independently_verified=1,raw=str(raw)))
 assert len(phase_rows)==3;write('phase-functions.csv',phase_rows)
 write('transitions.csv',[dict(variant=v,entry_phase=entry,next_phase=next_phase,status=status,returns=count,raw=str(raw)) for (v,entry,next_phase,status),count in sorted(transitions.items())])
 # Static function sizes explain the duplicated reachable tails. These are
 # emitted BPF slots, not per-function processed-instruction counters.
 def elf(data):
  assert data[:6]==b'\x7fELF\x02\x01';offset=struct.unpack_from('<Q',data,40)[0];size,count,names=struct.unpack_from('<HHH',data,58);headers=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*size) for i in range(count)];sh=headers[names];strings=data[sh[4]:sh[4]+sh[5]]
  named={strings[h[0]:].split(b'\0')[0].decode():(h,data[h[4]:h[4]+h[5]]) for h in headers if h[1]!=8};return headers,named
 functions=[];controls=[];before=raw.parent/'proto-xattr-phases-20261014-preflight'
 for variant in (0,1,2):
  data=payload(f'{variant}.o');headers,sections=elf(data);h,symbols=sections['.symtab'];strh=headers[h[6]];strings=data[strh[4]:strh[4]+strh[5]]
  for off in range(0,len(symbols),h[9]):
   index,info,other,section,value,size=struct.unpack_from('<IBBHQQ',symbols,off);name=strings[index:].split(b'\0')[0].decode()
   if info&15!=2 or not name.startswith(('xattr_phase_','xattr_resolve_step')):continue
   assert size%8==0 and info>>4==1 and other&3==0
   functions.append(dict(variant=variant,function=name,bpf_slots=size//8,bytes=size,external_default_visibility=1,record_bytes=272 if variant else 48,raw=str(raw)))
  prior=elf(gzip.decompress((before/f'{variant}.o.gz').read_bytes()))[1]
  for name in ('.text','syscall'):
   assert sections[name][1]==prior[name][1];controls.append(dict(object=variant,section=name,bytes=len(sections[name][1]),equal=1,before_raw=str(before),after_raw=str(raw)))
 prior=elf(gzip.decompress((before/'native.o.gz').read_bytes()))[1];after=elf(payload('native.o'))[1];assert prior['.text'][1]==after['.text'][1]
 controls.append(dict(object='native',section='.text',bytes=len(after['.text'][1]),equal=1,before_raw=str(before),after_raw=str(raw)))
 assert len([f for f in functions if f['variant']==2])==4
 assert sum(f['bpf_slots'] for f in functions if f['variant']==2)-sum(f['bpf_slots'] for f in functions if f['variant']==1)==243
 write('function-sizes.csv',functions);write('code-control.csv',controls)
 write('attempts.csv',[dict(stage='preflight',raw='results/proto-xattr-phases-20261014-preflight/',outcome='All three BPF forms and native body emit successfully; no KVM'),dict(stage='separate native and BPF KVM',raw=str(raw),outcome='302 original calls and 604 compiled comparisons; identical results, ordered source effects and all saved record words at every pending/completed return'),dict(stage='report correction',raw=str(raw),outcome='Initial report assumed earlier WK loop_bound label; captured current row is verifier_limit. Accept either selected class; raw verdicts and all executable bytes unchanged')])
 print(json.dumps(dict(original_calls=302,compiled_comparisons=604,reads=reads*2,writes=writes*2,source_backedges=sum(edges.values()),phase_edges=dict(edges),coverage=dict(coverage),errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()
