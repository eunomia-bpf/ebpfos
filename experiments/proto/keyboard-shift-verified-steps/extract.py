#!/usr/bin/env python3
"""Audit the two KVM streams; report source edges without changing IR."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000
HEAD=608

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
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
  assert int(c['pending'])==(e['outer_backedges']+e['inner_backedges'])//int(c['quantum']) and int(c['phase1'])+int(c['phase2'])==int(c['pending'])
  assert all(c[f'phase{i}']=='0' for i in range(3,9))
 assert table('compiled/verdict.csv')==[{'cases':'10752','admitted':'2','errors':'0'}]
 measurements=[]
 for x in table('compiled/admission.csv'):
  q=int(x['quantum']);log=read(f'compiled/{q}-verifier.log')
  work,limit,maximum,total,peak=map(int,re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1]);assert limit==1000000
  if q:
   assert x['rc']=='0' and "('shift_compute_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   rejection=''
  else:
   assert int(x['rc'])<0;rejection=next(line.strip() for line in log.splitlines() if 'too large' in line or 'too complex' in line or 'infinite loop detected' in line)
  lines=read(f'shape-{q}.log').splitlines();assert 'source_edge,do_compute_shiftstate.bb.4,do_compute_shiftstate.bb.1' in lines
  k=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[k+1].split(','))
  assert loops==2 and record==slots*8 and (remaining,cuts)==((0,2) if q else (2,0))
  if q:assert (slots,record,spills)==(27,216,21) and 'phase,1,do_compute_shiftstate.bb.1' in lines
  selected=[c for c in cases if int(c['quantum'])==q];assert len(selected)==(5376 if q else 0)
  measurements.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],
   record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,
   peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q>0),independently_verified_group=int(q==16),
   cases=len(selected),events=sum(int(c['events']) for c in selected),writes=sum(edges[int(c["id"])]["writes"] for c in selected),pending=sum(int(c['pending']) for c in selected),
   maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection=rejection,raw=str(raw)))
 selection=json.loads(read('selection.json'));blocker=selection['blocker']
 assert blocker['callee']=='do_compute_shiftstate' and blocker['functions']==841 and not selection['previous_measured_readmes']
 assert blocker['cause'].startswith('loop_bound:') and not selection['per_function']['admitted']
 priority=[dict(function=blocker['callee'],wk_run=selection['wk_run'],busybox_paths=blocker['functions'],cause=blocker['cause'],
  original_admission_gain=0,new_operations=0)]
 boundaries=[]
 for phase,latch,header,column,condition,values in [(1,'do_compute_shiftstate.bb.4','do_compute_shiftstate.bb.1','outer_backedges','unconditional after next key index and shift accumulator PHI stores','key table pointer word 6; shift accumulator word 18; next key index word 19'),
  (2,'_find_next_bit.bb.4.i','_find_next_bit.bb.3.i','inner_backedges','newly read bitmap word is zero','key table pointer word 6; saved accumulator reload word 25; most recently read word index word 20')]:
  count=sum(e[column] for e in edges);pending=sum(int(c[f'phase{phase}']) for c in cases if c['quantum']=='1');assert count==pending
  boundaries.append(dict(phase=phase,latch=latch,header=header,condition=condition,saved_values=values,conservative_words=27,record_bytes=216,native_backedges=count,compiled_pending=pending,raw=str(raw)))
 for c in cases:
  if c['quantum']=='1':
   e=edges[int(c['id'])];assert int(c['phase1'])==e['outer_backedges'] and int(c['phase2'])==e['inner_backedges']
 ir=read('1.ll');start=ir.index('define i64 @shift_compute_step(');body=ir[start:ir.index('\n}',start)]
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
 meanings={0:'unused',1:'unused',2:'unused',3:'unused',4:'phase 0 initial / 1 next key / 2 next bitmap word / 3 complete',5:'diagnostic completion cell; source returns void',
  6:'key_maps[0] pointer sampled once after clearing counters',7:'next-bit start low 32 bits',8:'initial bitmap word index',9:'masked initial bitmap word',10:'initial word base bit index',
  11:'next bitmap word index',12:'next bitmap word base bit index',13:'newly loaded bitmap word',14:'helper selected bit index',15:'selected raw key symbol',16:'new shift accumulator',17:'selected key index plus one',
  18:'outer-loop shift accumulator PHI',19:'outer-loop next key index PHI',20:'inner-loop most recently examined bitmap word index PHI',21:'selected word base bit index PHI',22:'selected nonzero word PHI',
  23:'helper result PHI; selected key or 256',24:'shift accumulator after current key PHI',25:'cross-block shift accumulator PHI reload; preserved during nested word scan',26:'cross-block helper result PHI reload'}
 saved=[dict(word=i,byte_offset=i*8,meaning=meanings[i],stored_values='; '.join(sorted(stores[i])),raw=str(raw)) for i in range(27)]
 assert 'reload word 24' in stores[18] and 'reload word 17' in stores[19] and 'reload word 11' in stores[20]
 coverage=[]
 for pattern in range(8):
  subset=[e for e in edges if int(e['pattern'])==pattern]
  coverage.append(dict(pattern=pattern,original_calls=len(subset),compiled_comparisons=len(subset)*2,selected_keys=sum(e['selected_keys'] for e in subset),matched_keys=sum(e['matched_keys'] for e in subset),
   cap_shift_keys=sum(e['cap_shift_keys'] for e in subset),bitmap_reads=sum(e['bitmap_reads'] for e in subset),outer_backedges=sum(e['outer_backedges'] for e in subset),inner_backedges=sum(e['inner_backedges'] for e in subset),
   counter_wrap_cases=sum(e['matched_keys']==256 and e['counter0']==0 and e['shift_state']==1 for e in subset),errors=0,raw=str(raw)))
 attempts=[dict(stage='root inspection',raw='results/proto-keyboard-shift-20261013-preflight/extraction.log.gz',outcome='actual _find_next_bit call and source global fields identified'),
  dict(stage='real helper extraction',raw='results/proto-keyboard-shift-20261013-preflight/extraction-closure.log.gz',outcome='canonical root and bitmap helper retained; no guest'),
  dict(stage='existing compiler preparation',raw=str(raw),outcome='existing LLVM MC pass lifts one instruction; existing zero-count pass lowers one intrinsic; no new KOperation'),
  dict(stage='native KVM',raw=str(raw)+'/native/',outcome='5376 original calls and 5376 observations; zero errors'),
  dict(stage='compiled KVM',raw=str(raw)+'/compiled/',outcome='10752 comparisons; step and group independent; unsplit exceeds unchanged million-instruction budget')]
 attempts.append(dict(stage='initial report',raw=str(raw)+'/extract-initial-replay.log.gz',outcome='report-only variable shadowing TypeError; fixed extract reads same completed guests; replay is not a guest rerun'))
 compact=[dict(quantum=c['quantum'],id=c['id'],events=c['events'],pending=c['pending'],errors=0) for c in cases]
 for name,data in [('measurements.csv',measurements),('boundaries.csv',boundaries),('saved-state.csv',saved),('coverage.csv',coverage),('priority.csv',priority),
  ('attempts.csv',attempts),('native-edges.csv',edges),('cases.csv',compact)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(json.dumps(dict(original_calls=len(native),compiled_comparisons=len(cases),events=sum(int(c['events']) for c in cases),
  writes=sum(edges[int(c["id"])]["writes"] for c in cases),outer_backedges=sum(e['outer_backedges'] for e in edges),inner_backedges=sum(e['inner_backedges'] for e in edges),errors=0,measurements=measurements),indent=2))
if __name__=='__main__':main()
