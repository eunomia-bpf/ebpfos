#!/usr/bin/env python3
"""Audit the proved guard rewrite, unchanged records and native source effects."""
import argparse,csv,gzip,io,json,re,struct
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000
HEAD=608

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def payload(name):
  path=raw/(name+'.gz')
  return gzip.decompress(path.read_bytes()) if path.exists() else gzip.decompress(gzip.decompress((raw/(name+'.gz.gz')).read_bytes()))
 def read(name):return payload(name).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 context=json.loads(read('context.json'));assert all(json.loads(read(mode+'-command.json'))['image_sha256']==context['image_sha256'] for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');assert len(native)==5376 and len(cases)==10752
 edges=[]
 for line,n in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  assert all(n[k]=='0' for k in ('model_errors','trace_errors','access_errors','errors'))
  words=list(map(int,line.split()));identity,result,count=words[:3]
  assert identity==int(n['id']) and result==0 and count==int(n['events']) and len(words)==3+count*3
  trace=[words[i:i+3] for i in range(3,len(words),3)];cursor=0
  def take(off,flags):
   nonlocal cursor
   x=trace[cursor];cursor+=1;assert x[:2]==[off,flags],(identity,cursor,x,off,flags);return x[2]
  assert take(64,264)==0 and take(128,274)==0 and take(512,528)==BASE+3072
  position=state=selected=matched=cap=outer=inner=words_read=skipped=0;counters=[0]*9
  while position<256:
   index=position//64;word=take(256+8*index,16);words_read+=1;masked=word&(((1<<64)-1)<<(position%64))
   while not masked:
    index+=1
    if index>=4:break
    word=take(256+8*index,16);words_read+=1;masked=word
    if not masked:inner+=1
   if index>=4:break
   bit=index*64+(masked&-masked).bit_length()-1;selected+=1
   encoded=take(3072+2*bit,4);kind=(encoded>>8)^0xf0
   if kind in (7,12):
    value=encoded&255
    if value==8:value=0;cap+=1
    assert value<9 and take(128+value,2)==counters[value]
    counters[value]=(counters[value]+1)&255;assert take(128+value,258)==counters[value]
    state|=1<<value;assert take(64,264)==state;matched+=1
   else:skipped+=1
   position=bit+1;outer+=1
  assert cursor==count and selected==int(n['selected_keys']) and state==int(n['shift_state']) and counters[0]==int(n['counter0'])
  writes=sum(bool(x[1]&256) for x in trace);assert writes==int(n['writes'])==2+2*matched
  assert sum(x[0]==128 and x[1]==274 for x in trace)==1 and sum(x[0]==512 and x[1]==528 for x in trace)==1
  edges.append(dict(id=identity,bitmap=n['bitmap'],pattern=n['pattern'],seed=n['seed'],selected_keys=selected,matched_keys=matched,skipped_keys=skipped,
   cap_shift_keys=cap,bitmap_reads=words_read,outer_backedges=outer,inner_backedges=inner,shift_state=state,counter0=counters[0],events=count,writes=writes,raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])]
  assert c['events']==n['events'] and int(c['calls'])==int(c['pending'])+3
  assert int(c['quantum']) in (1,2) and int(c['pending'])==e['outer_backedges']
  assert int(c['phase1'])==e['outer_backedges'] and int(c['phase2'])==0
  assert all(c[f'phase{i}']=='0' for i in range(3,9))
 assert table('compiled/verdict.csv')==[{'cases':'10752','admitted':'2','errors':'0'}]
 measurements=[];stacks=[];sites=[];accesses=[]
 for x in table('compiled/admission.csv'):
  q=int(x['quantum']);log=read(f'compiled/{q}-verifier.log')
  work,limit,maximum,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('shift_compute_step') is safe for any args" in log
   assert all("('"+name+"') is safe for any args" in log for name in ('probe_read','probe_write'))
   rejection=''
  else:
   assert int(x['rc'])<0;rejection=next(line.strip() for line in log.splitlines() if 'too large' in line or 'too complex' in line or 'infinite loop detected' in line)
  lines=read(f'shape-{q}.log').splitlines();assert 'source_edge,do_compute_shiftstate.bb.4,do_compute_shiftstate.bb.1' in lines
  k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','))
  assert loops==2 and record==slots*8 and (remaining,cuts)==((1,1) if q else (2,0))
  if q:assert (slots,record,spills)==(27,216,21) and 'phase,1,do_compute_shiftstate.bb.1' in lines
  sizes=[(name,int(size,16)) for name,size in re.findall(r'Functions: \[([^\]]+)\]\n    Size: 0x([0-9A-Fa-f]+)',read(f'stack-{q}.log'))];assert sizes
  stacks.extend(dict(variant=q,function=name,backend_stack_bytes=size,raw=str(raw)) for name,size in sizes)
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(5376 if q else 0)
  measurements.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],backend_stack_bytes=sum(size for _,size in sizes),
   record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,
   peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),inner_loop_retained=int(q>0),normalized_guard=int(q==2),
   cases=len(selected),events=sum(int(c['events']) for c in selected),writes=sum(edges[int(c["id"])]["writes"] for c in selected),pending=sum(int(c['pending']) for c in selected),
   maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));blocker=selection['row']
 assert blocker['function']=='do_compute_shiftstate' and blocker['paths_blocked']=='841'
 assert blocker['cause'].startswith('loop_bound:')
 priority=[dict(function=blocker['function'],wk_run=selection['wk_run'],busybox_paths=blocker['paths_blocked'],cause=blocker['cause'],
  original_admission_gain=0,new_operations=0)]
 boundaries=[]
 for phase,latch,header,column,condition,values in [(1,'do_compute_shiftstate.bb.4','do_compute_shiftstate.bb.1','outer_backedges','unconditional after next key index and shift accumulator PHI stores','key table pointer word 6; shift accumulator word 18; next key index word 19'),
  (2,'_find_next_bit.bb.4.i','_find_next_bit.bb.3.i','inner_backedges','newly read bitmap word is zero','key table pointer word 6; saved accumulator reload word 25; most recently read word index word 20')]:
  count=sum(e[column] for e in edges);pending=sum(int(c[f'phase{phase}']) for c in cases if c['quantum']=='1');assert pending==(count if phase==1 else 0)
  boundaries.append(dict(source_loop=phase,cut=int(phase==1),inner_loop_source_bound='initial start <256; index advances to4; source checks index*64<256' if phase==2 else '',latch=latch,header=header,condition=condition,saved_values=values,conservative_words=27,record_bytes=216,native_backedges=count,compiled_pending=pending,raw=str(raw)))
 for c in cases:
  if c['quantum']=='1':
   e=edges[int(c['id'])];assert int(c['phase1'])==e['outer_backedges'] and int(c['phase2'])==0
 ir=read('1.ll');start=re.search(r'^define[^\n]*@shift_compute_step\(',ir,re.M).start();body=ir[start:ir.index('\n}',start)]
 fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
 definitions={name:expr.split(', !dbg')[0] for name,expr in re.findall(r'^  (%[\w.]+) = (.*)$',body,re.M)}
 def origin(value):
  if not value.startswith('%'):return value
  expr=definitions[value];conversion=re.match(r'(?:zext|trunc|ptrtoint|inttoptr) \w+ (%[\w.]+) to \w+',expr)
  if conversion:return origin(conversion[1])
  reload=re.match(r'load i64, ptr (%state\.slot\w*)',expr)
  if reload:return 'reload word '+str(fields[reload[1]])
  return value
 stores={i:set() for i in range(27)}
 for value,field in re.findall(r'store i64 ([%\w.]+), ptr (%state\.slot\w*)',body):stores[fields[field]].add(origin(value))
 meanings={0:'unused',1:'unused',2:'unused',3:'unused',4:'both forms: 0 initial / 1 next key / 2 complete',5:'diagnostic completion cell; source returns void',
  6:'key_maps[0] pointer sampled once after clearing counters',7:'next-bit start low 32 bits',8:'initial bitmap word index',9:'masked initial bitmap word',10:'initial word base bit index',
  11:'next bitmap word index',12:'next bitmap word base bit index',13:'newly loaded bitmap word',14:'helper selected bit index',15:'selected raw key symbol',16:'new shift accumulator',17:'selected key index plus one',
  18:'outer-loop shift accumulator PHI',19:'outer-loop next key index PHI',20:'inner-loop most recently examined bitmap word index PHI',21:'selected word base bit index PHI',22:'selected nonzero word PHI',
  23:'helper result PHI; selected key or 256',24:'shift accumulator after current key PHI',25:'cross-block shift accumulator PHI reload; preserved during nested word scan',26:'cross-block helper result PHI reload'}
 saved=[dict(word=i,byte_offset=i*8,meaning=meanings[i],stored_values='; '.join(sorted(stores[i])),raw=str(raw)) for i in range(27)]

 coverage=[]
 for pattern in range(8):
  subset=[e for e in edges if int(e['pattern'])==pattern]
  coverage.append(dict(pattern=pattern,original_calls=len(subset),compiled_comparisons=len(subset)*2,selected_keys=sum(e['selected_keys'] for e in subset),matched_keys=sum(e['matched_keys'] for e in subset),
   cap_shift_keys=sum(e['cap_shift_keys'] for e in subset),bitmap_reads=sum(e['bitmap_reads'] for e in subset),outer_backedges=sum(e['outer_backedges'] for e in subset),inner_backedges=sum(e['inner_backedges'] for e in subset),
   counter_wrap_cases=sum(e['matched_keys']==256 and e['counter0']==0 and e['shift_state']==1 for e in subset),errors=0,raw=str(raw)))
 # Compare records only at source positions shared by both forms. The
 # Every returned record has a counterpart at the same source position.
 blob=payload('compiled/records.bin');stride=(4+256+4)*8;assert len(blob)%stride==0
 seen=Counter();pending=Counter();complete=Counter();common={};paired=0;inner_snapshots=0
 for pos in range(0,len(blob),stride):
  v=struct.unpack_from('<264Q',blob,pos);q,identity,call,status=v[:4];frame=list(v[4:260]);controls=v[260:];assert q in (1,2) and status in (0,1)
  seen[q,identity]+=1;assert call==seen[q,identity] and controls[0]==0 and controls[2:]==(0,0) and controls[1]<=int(native[identity]['events'])
  assert frame[:4]==[0]*4 and not any(frame[27:]) and frame[5]==(0xa55a1234deadcafe if not status else 0)
  if not status:
   pending[q,identity]+=1;assert frame[4]==1
   key=(identity,'outer',int(controls[1]));assert frame[6]==BASE+3072
  else:
   complete[q,identity]+=1;assert frame[4]==2;key=(identity,'complete',int(controls[1]))
  record=tuple(frame)+controls
  if q==1:assert key not in common;common[key]=record
  else:assert common.pop(key)==record,(identity,call,status);paired+=1
 assert not common and inner_snapshots==0 and paired==sum(e['outer_backedges']+1 for e in edges)
 audited=[]
 for c in cases:
  q,identity=int(c['quantum']),int(c['id']);assert pending[q,identity]==int(c['pending']) and complete[q,identity]==1 and seen[q,identity]==int(c['pending'])+1
  audited.append(dict(variant=q,id=identity,pending=pending[q,identity],completed=1,common_record_pairs=edges[identity]['outer_backedges']+1,compared_words=256,control_words=4,errors=0))
 for q in (1,2):
  body=re.search(r'^define[^\n]*@shift_compute_step\(.*?^}',read(f'{q}.ll'),re.M|re.S).group();fields={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
  blocks=dict(re.findall(r'^([\w.]+):[^\n]*\n(.*?)(?=^[\w.]+:|\Z)',body,re.M|re.S));ordered=[]
  for block,text in blocks.items():
   for field in re.findall(r'store i64 [^,]+, ptr (%state\.slot\w*)',text):
    word=fields[field];sites.append(dict(variant=q,block=block,word=word,raw=str(raw)))
    if word>=6:ordered.append((block,word))
  if q==1:control_sites=ordered
  else:assert ordered==control_sites
  assert len(ordered)==29
  loads=len(re.findall(r'load i64, ptr ',body));stores=len(re.findall(r'store i64 ',body));assert (loads,stores)==(4,32)
  accesses.append(dict(variant=q,record_load_sites=loads,record_store_sites=stores,unchanged_saved_store_sites=len(ordered),raw=str(raw)))
 def sections(data):
  assert data[:6]==b'\x7fELF\x02\x01';offset=struct.unpack_from('<Q',data,40)[0];size,count,names=struct.unpack_from('<HHH',data,58);hs=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*size) for i in range(count)];h=hs[names];strings=data[h[4]:h[4]+h[5]]
  return {strings[h[0]:].split(b'\0')[0].decode():data[h[4]:h[4]+h[5]] for h in hs if h[1]!=8}
 controls=[]
 for prior in ('proto-keyboard-guard-20261014-preflight',):
  before=raw.parent/prior
  for name in ('0','1','2','native'):
   old=sections(gzip.decompress((before/(name+'.o.gz')).read_bytes()));new=sections(payload(name+'.o'))
   for section in ['.text']+(['syscall'] if name!='native' else []):
    assert old[section]==new[section];controls.append(dict(object=name,section=section,bytes=len(new[section]),equal=1,before_raw=str(before),after_raw=str(raw)))
 # The scaled-guard control must remain the preceding outer-only object.
 before=raw.parent/'proto-keyboard-select-20261014-02';old=sections(gzip.decompress((before/'2.o.gz').read_bytes()));new=sections(payload('1.o'))
 for section in ('.text','syscall'):
  assert old[section]==new[section];controls.append(dict(object='previous2/current1',section=section,bytes=len(new[section]),equal=1,before_raw=str(before),after_raw=str(raw)))
 incoming=[]
 for q in (1,2):
  for phase,word in re.findall(r'^incoming_cell,(\d+),(\d+)$',read(f'shape-{q}.log'),re.M):incoming.append(dict(variant=q,phase=int(phase),word=int(word),raw=str(raw)))
 assert [(r['phase'],r['word']) for r in incoming if r['variant']==2]==[(1,6),(1,18),(1,19)]
 # The only LLVM instruction change is the existing guard's two operands.
 bodies=[re.search(r'^define[^\n]*@shift_compute_step\(.*?^}',read(f'{q}.ll'),re.M|re.S).group() for q in (1,2)]
 old='icmp ult i64 %_find_next_bit.bb.3.i.v2, 256';new='icmp ult i64 %_find_next_bit.bb.3.i.v1, 4'
 assert bodies[0].count(old)==1 and bodies[1].count(new)==1 and bodies[0].replace(old,new)==bodies[1]
 shape=read('shape-2.log');assert 'guard_entry_range,_find_next_bit.bb.3.i,[0,4)' in shape
 proof=re.findall(r'^normalized_guard,([^,]+),(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)$',shape,re.M);assert proof==[('_find_next_bit.bb.3.i','64','6','256','4','0','3')]
 guards=[dict(header=h,width=int(width),shift=int(shift),scaled_limit=int(cap),word_limit=int(bound),entry_min=int(lo),entry_max=int(hi),guard='replace (next<<6)<256 by next<4; no new predicate',proof='initial phi in0..3; next in1..4; shift <=256 without wrap; true edge restores phi<4; every backedge traverses true edge',raw=str(raw)) for h,width,shift,cap,bound,lo,hi in proof]
 attempts=[dict(attempt='preflight',raw='results/proto-keyboard-guard-20261014-preflight',outcome='LLVM infers entry range[0,4); one guard changes; all objects emit; no guest'),dict(attempt='01',raw=str(raw),outcome='First separate native/BPF KVM pair; same cut/state/source events; guard comparison only')]
 compact=[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]
 for name,data in [('measurements.csv',measurements),('boundaries.csv',boundaries),('saved-state.csv',saved),('coverage.csv',coverage),('priority.csv',priority),
  ('attempts.csv',attempts),('native-edges.csv',edges),('cases.csv',compact),('record-audit.csv',audited),('incoming-cells.csv',incoming),('record-store-sites.csv',sites),('record-accesses.csv',accesses),('code-control.csv',controls),('stack.csv',stacks),('guard-proof.csv',guards)]:
  if name in ('measurements.csv','cases.csv'):data=[{'variant':r['quantum'],**{k:v for k,v in r.items() if k!='quantum'}} for r in data]
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(json.dumps(dict(original_calls=len(native),compiled_comparisons=len(cases),events=sum(int(c['events']) for c in cases),
  writes=sum(edges[int(c["id"])]["writes"] for c in cases),outer_backedges=sum(e['outer_backedges'] for e in edges),inner_backedges=sum(e['inner_backedges'] for e in edges),snapshots=len(blob)//stride,paired_records=paired,inner_snapshots=inner_snapshots,errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()
