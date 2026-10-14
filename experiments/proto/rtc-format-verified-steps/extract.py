#!/usr/bin/env python3
"""Audit separate KVM streams, source edge markers and the emitted saved state."""
import argparse,csv,gzip,io,json,re
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000

def formats():
 out=['DR','DRd','DRt','DRr','DRs','DRrs','DRsr','DRdrs','DRtsr','DRrrrrssssrrs','DRdssrrs','DRtrrss','DRrsd','DRsrt','DRrXignored']
 for length in (7,17,63,255):out += ['DR'+'r'*length,'DRd'+'s'*length,'DRt'+''.join('s' if i%3 else 'r' for i in range(length))]
 return out

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 def write(name,rows):
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==972 and len(cases)==1944
 edges=[];phase_counts=Counter();phase_pending=Counter();phase_order=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('model_errors','trace_errors','access_errors','errors')) and n['result']==n['expected']
  words=list(map(int,line.split()));identity,result,count=words[:3];assert identity==int(n['id']) and result==int(n['result']) and count==int(n['events']) and len(words)==3+count*3
  trace=[words[i:i+3] for i in range(3,len(words),3)];order=[];writes=reads=zeros=private_reads=private_writes=output_writes=0
  for off,flags,value in trace:
   if not flags:assert 1<=off<=26 and value==0;order.append(off);continue
   width=(flags&255)>>1;assert width in (1,2,4,8,24) and off+width<=32768
   if flags&256:
    writes+=1
    if 128<=off<128+int(n['capacity']):assert width==1;output_writes+=1
    else:assert 24000<=off and off+width<=24144;private_writes+=1
   else:
    reads+=1
    if 24000<=off<24144:private_reads+=1
   if width==24:assert flags==304 and value==0 and (off-24000)%24==0;zeros+=1
  fmt=formats()[int(n['format'])];selected=fmt[2:];have_date=not selected.startswith('t');have_time=not selected.startswith('d');options=selected[1:] if selected[:1] in ('d','t') else selected
  recognized=''
  for c in options:
   if c not in 'rs':break
   recognized+=c
  counts=Counter(order);assert counts[1]==recognized.count('r') and counts[2]==recognized.count('s')
  chars=[(off,value) for off,flags,value in trace if flags==2 and 1024<=off<1024+len(fmt)+1]
  start=3 if selected[:1] in ('d','t') else 2;expected_reads=[(1026,ord(fmt[2]) if len(fmt)>2 else 0)]+[(1024+i,ord(fmt[i]) if i<len(fmt) else 0) for i in range(start,start+len(recognized)+1)];assert chars==expected_reads
  assert zeros==3*have_date+3*have_time and len(order)==int(n['backedges'])
  assert output_writes==min(int(n['capacity']),result-BASE-128)
  phase_counts.update(counts);phase_order.append(order)
  edges.append(dict(id=identity,format=n['format'],profile=n['profile'],capacity=n['capacity'],recognized_options=len(recognized),raw_options=counts[1],space_options=counts[2],backedges=len(order),events=count,reads=reads,writes=writes,zero_initializations=zeros,private_reads=private_reads,private_writes=private_writes,output_writes=output_writes,result=result,errors=0))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  identity=int(c['id']);q=int(c['quantum']);e=edges[identity];order=phase_order[identity];assert int(c['events'])==e['events'] and int(c['calls'])==int(c['pending'])+3 and int(c['pending'])==len(order)//q
  expected=Counter(order[q-1::q]);assert all(int(c[f'phase{i}'])==expected[i] for i in range(1,65))
  if q==1:phase_pending.update(expected)
 assert phase_counts==phase_pending
 assert table('compiled/verdict.csv')==[{'cases':'1944','admitted':'2','errors':'0'}]
 measurements=[]
 for x in table('compiled/admission.csv'):
  q=int(x['quantum']);log=read(f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('rtc_format_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:assert x['rc']=='-7';rejection=next(l.strip() for l in log.splitlines() if 'too complex' in l);assert '8193 jumps' in rejection
  lines=read(f'shape-{q}.log').splitlines();k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','));assert loops==26 and record==slots*8 and (remaining,cuts)==((0,26) if q else (26,0))
  if q:assert (slots,record,spills)==(407,3256,401)
  assert 'scratch_total,144' in lines and 'actual_inlined_calls,32' in lines
  for line in lines:
   if line.startswith('constant_bytes,'):
    name,*numbers=line.split(',')[1:];data=list(map(int,numbers));expected=list(b'0123456789ABCDEF\0') if name=='hex_asc_upper' else [c for i in range(100) for c in (48+i%10,48+i//10)];assert data==expected
  selected=[c for c in cases if int(c['quantum'])==q]
  measurements.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,scratch_bytes=144,total_saved_bytes=record+144,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),memory_reads=sum(e['reads'] for e in edges) if q else 0,memory_writes=sum(e['writes'] for e in edges) if q else 0,edge_markers=sum(e['backedges'] for e in edges) if q else 0,pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));blocker=selection['blocker'];assert blocker['callee']=='rtc_str' and blocker['functions']==841 and not selection['previous_measured_readmes'];assert blocker['cause'].startswith('verifier_limit:') and not selection['per_function']['admitted']
 write('priority.csv',[dict(function=blocker['callee'],wk_run=selection['wk_run'],busybox_paths=blocker['functions'],cause=blocker['cause'],original_admission_gain=0,new_operations=0)])
 ir=read('1.ll');start=ir.index('define i64 @rtc_format_step(');body=ir[start:ir.index('\n}',start)];fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)};definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  if reload:return 'reload word '+str(fields[reload[1]])
  return value
 stores={i:set() for i in range(407)}
 for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 meaning={0:'output pointer argument',1:'end pointer argument',2:'rtc_time pointer argument',3:'format pointer argument',4:'phase 0 initial / 1..26 resume / 27 complete',5:'returned logical output pointer',6:'captured output pointer',7:'captured end pointer',8:'captured rtc_time pointer',9:'captured format pointer',10:'next 32-bit format index',11:'adjusted 32-bit year captured before formatting',12:'adjusted 32-bit month captured before year formatting',13:'sign-extended year passed as unsigned decimal value',199:'outer raw flag PHI',200:'outer separator flag PHI',201:'outer format index PHI',202:'inner separator flag PHI',203:'inner format index PHI',313:'carried have_date choice',314:'carried have_time choice',315:'carried raw flag across inner resumption',316:'carried current separator flag'}
 write('saved-state.csv',[dict(word=i,byte_offset=i*8,meaning=meaning.get(i,'cross-block SSA or PHI; exact source definitions below'),stored_values='; '.join(sorted(stores[i])),raw=str(raw)) for i in range(407)])
 originals=[l.split(',')[1:] for l in read('shape-1.log').splitlines() if l.startswith('original_edge,')];native_originals=[l.split(',')[1:] for l in read('native-shape.log').splitlines() if l.startswith('original_edge,')];assert originals==native_originals and len(originals)==26
 phases={int(n):header for n,header in re.findall(r'^phase,(\d+),([^\n]+)',read('shape-1.log'),re.M)};boundaries=[]
 for n,latch,header in originals:
  phase=int(n);assert phases[phase]==header
  block=body.split(header+':',1)[1].split('\n\n',1)[0];loaded=[fields[f] for f in re.findall(r'load i64, ptr (%state\.slot\w*)',block)]
  purpose=('raw option r; retain separator and next format index' if phase==1 else 'space option s; retain raw choice and next format index' if phase==2 else ('year','month','day','hour','minute','second')[(phase-3)//4]+' '+('field zero-padding','precision zero-padding','reversed digit output','trailing spaces')[(phase-3)%4])
  boundaries.append(dict(phase=phase,latch=latch,header=header,fixture_edge_block='source.edge.'+n,purpose=purpose,header_loaded_words=';'.join(map(str,loaded)),native_edges=phase_counts[phase],single_step_pending=phase_pending[phase],resumption='reload saved PHIs at header; no array reinitialization; retain all previous source writes',raw=str(raw)))
 write('boundaries.csv',boundaries)
 write('scratch.csv',[dict(field=field,fixture_byte_offset=24000+i*24,bytes=24,zero_initialization='once at entry to this number expansion; never on digit-loop resumption',lifetime='private array remains until source number returns',raw=str(raw)) for i,field in enumerate(('year','month','day','hour','minute','second'))])
 coverage=[]
 for label,pred in [('empty_output',lambda e:int(e['capacity'])==0),('one_byte_output',lambda e:int(e['capacity'])==1),('complete_output',lambda e:int(e['capacity'])==128),('negative_time_fields',lambda e:int(e['profile'])==2),('large_decimal_fields',lambda e:int(e['profile'])==3),('long_options_255',lambda e:e['recognized_options']==255),('raw_and_space',lambda e:e['raw_options'] and e['space_options']),('date_only',lambda e:formats()[int(e['format'])][2:3]=='d'),('time_only',lambda e:formats()[int(e['format'])][2:3]=='t')]:
  subset=[e for e in edges if pred(e)];assert subset;coverage.append(dict(category=label,original_calls=len(subset),compiled_comparisons=len(subset)*2,events=sum(e['events'] for e in subset),memory_writes=sum(e['writes'] for e in subset),private_reads=sum(e['private_reads'] for e in subset),backedges=sum(e['backedges'] for e in subset),errors=0,raw=str(raw)))
 write('coverage.csv',coverage);write('native-edges.csv',edges);write('cases.csv',[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]);write('measurements.csv',measurements)
 attempts=[dict(attempt='preflight',native_calls=0,compiled_comparisons=0,load_rc='',root_verified=0,processed='',result='root-only extraction exposes date/time; five-body graph exposes decimal helpers; seven-body actual closure then reduced; no guest',raw='results/proto-rtc-format-20261014-preflight/'),dict(attempt='01',native_calls=0,compiled_comparisons=0,load_rc='',root_verified=0,processed='',result='LLVM rejects constant-expression instructions inserted before PHIs; fixed predecessor insertion; no guest',raw='results/proto-rtc-format-20261014-01/')]
 failures={2:'unobserved 24-byte compiler-inserted scratch zeros become scalar stores',3:'bytewise reader reassociates checked displacement with unbounded original address',4:'private byte helper loses own guard through caller specialization',5:'reader admits; zero-initializer has same checked displacement/address mismatch',6:'all objects checked; 1944 compiled comparisons match'}
 for i in range(2,7):
  arm=Path(f'results/proto-rtc-format-20261014-{i:02d}');log=gzip.decompress((arm/'compiled/1-verifier.log.gz').read_bytes()).decode();adm=list(csv.DictReader(io.StringIO(gzip.decompress((arm/'compiled/admission.csv.gz').read_bytes()).decode())));work=re.findall(r'processed (\d+) insns',log)[-1];assert gzip.decompress((arm/'native/control.rc.gz').read_bytes()).strip()==b'0'
  attempts.append(dict(attempt=f'{i:02d}',native_calls=972,compiled_comparisons=1944 if i==6 else 0,load_rc=next(x['rc'] for x in adm if x['quantum']=='1'),root_verified=int("('rtc_format_step') is safe for any args" in log),processed=work,result=failures[i],raw=str(arm)))
 write('attempts.csv',attempts)
 print(json.dumps(dict(original_calls=972,compiled_comparisons=1944,events=sum(e['events'] for e in edges)*2,memory_reads=sum(e['reads'] for e in edges)*2,memory_writes=sum(e['writes'] for e in edges)*2,source_backedges=sum(e['backedges'] for e in edges),tested_phases=sorted(phase_counts),errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()
